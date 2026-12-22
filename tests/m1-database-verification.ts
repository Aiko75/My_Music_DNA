import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import pg from "pg";
import { PrismaPg } from "@prisma/adapter-pg";
import { PrismaClient } from "../apps/api/generated/prisma/client.ts";

const tables = ["works", "recordings", "artists", "work_artists", "recording_artists",
  "provider_contents", "metadata_sources", "catalog_provenance", "jobs", "import_jobs", "data_state"];
const counts = [3, 3, 2, 3, 2, 5, 1, 4, 2, 2, 1];
const fixture = readFileSync(new URL("./fixtures/m1-fixtures.sql", import.meta.url), "utf8");
const custom = readFileSync(new URL("../database/preparation/m1-constraints.sql", import.meta.url), "utf8");
function scoped(key: string, target: string, role: string) {
  const url = process.env[key];
  const u = new URL(url ?? "");
  assert.deepEqual([u.protocol, u.hostname, u.port, u.pathname, u.username],
    ["postgresql:", "127.0.0.1", "5433", "/" + target, role]);
  return url!;
}
const testUrl = scoped("TEST_MIGRATOR_URL", "music_dna_m1_test", "music_dna_migrator");
const apiUrl = scoped("TEST_RUNTIME_URL", "music_dna_m1_test", "music_dna_runtime");
const replayUrl = scoped("REPLAY_MIGRATOR_URL", "music_dna_m1_replay", "music_dna_migrator");
const db = new pg.Client({ connectionString: testUrl });
const replay = new pg.Client({ connectionString: replayUrl });
const api = new pg.Client({ connectionString: apiUrl });
const prisma = new PrismaClient({
  adapter: new PrismaPg({ connectionString: apiUrl, connectionTimeoutMillis: 5000 }),
});
const uuid = (group: number, n: number) => group + "0000000-0000-4000-8000-" + String(n).padStart(12, "0");
const [w1,w2,r1,a1,a2,c1,c2,c3,c4,c5,s1,j2,j3,missing] =
  [[1,1],[1,2],[2,1],[3,1],[3,2],[4,1],[4,2],[4,3],[4,4],[4,5],[6,1],[7,2],[7,3],[9,9]]
    .map(([g,n]) => "'" + uuid(g,n) + "'");
type Connection = InstanceType<typeof pg.Client>;
const rows = async (c: Connection, sql: string) => (await c.query(sql)).rows;
const scalar = async (c: Connection, sql: string) => Object.values((await rows(c, sql))[0])[0];
async function snapshot(c: Connection) {
  const result = [];
  for (const table of tables) {
    result.push(await scalar(c, "SELECT coalesce(jsonb_agg(to_jsonb(x) ORDER BY to_jsonb(x)), '[]'::jsonb) FROM " + table + " x"));
  }
  return result;
}
const triggerNames = [...custom.matchAll(/CREATE (?:CONSTRAINT )?TRIGGER "(\w+)"/g)].map(m => m[1]).sort();
const constraintNames = [...custom.matchAll(/ADD CONSTRAINT "(\w+)"/g)].map(m => m[1]).sort();
const structure = async (c: Connection) => ({
  schema: await rows(c, "SELECT table_name,column_name,udt_name,is_nullable,column_default FROM information_schema.columns WHERE table_schema='public' ORDER BY 1,ordinal_position"),
  constraints: await rows(c, "SELECT conname, pg_get_constraintdef(oid) AS definition FROM pg_constraint WHERE connamespace='public'::regnamespace ORDER BY 1"),
  triggers: await rows(c, "SELECT tgname, pg_get_triggerdef(oid) AS definition FROM pg_trigger WHERE NOT tgisinternal AND tgrelid IN (SELECT oid FROM pg_class WHERE relnamespace='public'::regnamespace) ORDER BY 1"),
  indexes: await rows(c, "SELECT indexname,indexdef FROM pg_indexes WHERE schemaname='public' ORDER BY 1"),
  functions: await rows(c, "SELECT proname,pg_get_functiondef(oid) AS definition FROM pg_proc WHERE pronamespace='public'::regnamespace ORDER BY 1"),
  enums: await rows(c, "SELECT typname,enumlabel FROM pg_type JOIN pg_enum ON pg_enum.enumtypid=pg_type.oid WHERE typnamespace='public'::regnamespace ORDER BY typname,enumsortorder"),
});
const passed: string[] = [];
async function test(id: number, fn: () => Promise<void>) {
  const label = "DB-" + String(id).padStart(2, "0");
  try { await fn(); passed.push(label); console.log(label, "PASS"); }
  catch (e) {
    console.log(label, "FAIL", e instanceof Error ? e.message : "unexpected error");
    throw e;
  }
}
async function rejected(c: Connection, sql: string, code: string) {
  const before = await snapshot(c);
  await c.query("BEGIN");
  try { await assert.rejects(c.query(sql), { code }); }
  finally { await c.query("ROLLBACK"); }
  assert.deepEqual(await snapshot(c), before);
}
async function rollback(c: Connection, action: () => Promise<void>) {
  const before = await snapshot(c);
  await c.query("BEGIN");
  try { await action(); }
  finally { await c.query("ROLLBACK"); }
  assert.deepEqual(await snapshot(c), before);
}
async function atCommit(statements: string[], fails: boolean) {
  const tx = new pg.Client({ connectionString: testUrl });
  await tx.connect();
  const before = await snapshot(db);
  try {
    await tx.query("BEGIN");
    for (const statement of statements) await tx.query(statement);
    if (fails) await assert.rejects(tx.query("COMMIT"), { code: "23514" });
    else await tx.query("COMMIT");
  } finally { await tx.end(); }
  if (fails) assert.deepEqual(await snapshot(db), before);
}
const newJob = "INSERT INTO jobs (id,type) VALUES (" + j3 + ",'import')";
const prov = (w: string, r: string) => "INSERT INTO catalog_provenance (id,work_id,recording_id,field_name,metadata_source_id,verification_status) VALUES (" + missing + "," + w + "," + r + ",'title'," + s1 + ",'verified')";
const rec = (work: string) => "INSERT INTO recordings (id,work_id,updated_at) VALUES (" + missing + "," + work + ",now())";
const credit = (role: string) => "INSERT INTO work_artists VALUES (" + w1 + "," + a1 + ",'" + role + "'," + s1 + ",'verified')";
const content = (provider: string) => "INSERT INTO provider_contents (id,provider,external_content_id,updated_at) VALUES (" + missing + ",'" + provider + "','fixture-only-mv',now())";
const count = (c: Connection, table: string, where = "true") => scalar(c, "SELECT count(*)::int FROM " + table + " WHERE " + where);
const changeCatalog = async (c: Connection) => {
  await c.query("UPDATE works SET title='Revised fixture' WHERE id=" + w1);
  await c.query("UPDATE catalog_provenance SET evidence_note='Revised evidence' WHERE work_id=" + w1);
  await c.query("UPDATE data_state SET data_version=data_version+1,updated_at=now() WHERE id=1");
};

async function verifyExisting() {
  assert.deepEqual(await structure(db), await structure(replay));
  const [testState] = await rows(db, "SELECT id,data_version FROM data_state");
  assert.equal(testState.id, 1);
  assert.ok(testState.data_version >= 2);
  assert.deepEqual(await rows(replay, "SELECT id,data_version FROM data_state"), [{ id: 1, data_version: 0 }]);
  const work = await prisma.work.findUniqueOrThrow({
    where: { id: uuid(1, 1) },
    include: { recordings: { orderBy: { id: "asc" } } },
  });
  assert.deepEqual(work.recordings.map(({ id }) => id), [uuid(2, 1), uuid(2, 2)]);
  console.log("PASS read-only checkpoint: catalog, versions, Prisma runtime relationship");
}

async function verifyFreshOrResume() {
  const expected = await structure(db);
  const version = await scalar(db, "SELECT data_version FROM data_state WHERE id=1");
  const resumeFixture = process.argv.includes("--resume-fixture");
  assert.equal(version, resumeFixture ? 1 : 0);
  await test(1, async () => {
    assert.deepEqual((await rows(db,"SELECT tablename FROM pg_tables WHERE schemaname='public' AND tablename<>'_prisma_migrations' ORDER BY 1")).map(r=>r.tablename), [...tables].sort());
    assert.deepEqual(expected.triggers.map(x=>x.tgname), triggerNames);
    assert.deepEqual(expected.constraints.map(x=>x.conname).filter(n=>constraintNames.includes(n)), constraintNames);
    if (resumeFixture) assert.deepEqual(await rows(replay,"SELECT id,data_version FROM data_state"), [{id:1,data_version:0}]);
    else assert.deepEqual(await rows(db,"SELECT id,data_version FROM data_state"), [{id:1,data_version:0}]);
  });
  await test(2, async () => {
    if (!resumeFixture) await db.query(fixture);
    const actualCounts = [];
    for (const table of tables) actualCounts.push(await count(db, table));
    assert.deepEqual(actualCounts, counts);
    assert.equal(await scalar(db,"SELECT data_version FROM data_state"),1);
    assert.equal(await scalar(db,"SELECT retry_of_job_id FROM jobs WHERE id="+j2),uuid(7,1));
  });
  await test(3, async () => {
    assert.equal(await count(db,"works","id IN ("+w1+","+w2+") AND title=(SELECT title FROM works WHERE id="+w1+")"),2);
    assert.equal(await count(db,"artists","id IN ("+a1+","+a2+") AND name=(SELECT name FROM artists WHERE id="+a1+")"),2);
    for (const [id, wanted] of [[1,[uuid(2,1),uuid(2,2)]],[3,[]]] as const) {
      const work=await prisma.work.findUniqueOrThrow({where:{id:uuid(1,id)},include:{recordings:{orderBy:{id:"asc"}}}});
      assert.deepEqual(work.recordings.map(r=>r.id),wanted);
    }
  });
  await test(4, async () => {
    assert.deepEqual(await rows(db,"SELECT recording_id,work_id FROM provider_contents JOIN recordings ON recordings.id=recording_id WHERE provider_contents.id IN ("+[c1,c2,c3]+") ORDER BY provider_contents.id"),
      [1,1,2].map(n=>({recording_id:uuid(2,n),work_id:uuid(1,1)})));
  });
  await test(5, async () => {await rejected(db,rec(missing),"23503");await rejected(db,rec("NULL"),"23502");});
  await test(6, async () => {await rejected(db,credit("composer"),"23505");await rollback(db,async()=>{await db.query(credit("arranger"));assert.equal(await count(db,"work_artists","work_id="+w1+" AND artist_id="+a1),3);});});
  await test(7, async () => {await rejected(db,content("youtube"),"23505");await rollback(db,async()=>{await db.query(content("mock"));assert.equal(await count(db,"provider_contents","external_content_id='fixture-only-mv'"),2);});});
  await test(8, async () => {await rejected(db,"UPDATE works SET title=' ' WHERE id="+w1,"23514");await rejected(db,"UPDATE artists SET name=' ' WHERE id="+a1,"23514");});
  await test(9, async () => {for(const n of [-1,0])await rejected(db,"UPDATE recordings SET duration_ms="+n+" WHERE id="+r1,"23514");await rollback(db,async()=>{await db.query("UPDATE recordings SET duration_ms=NULL WHERE id="+r1);assert.equal(await scalar(db,"SELECT duration_ms FROM recordings WHERE id="+r1),null);});});
  await test(10, async () => {await rejected(db,"UPDATE provider_contents SET resolution_status='resolved' WHERE id="+c5,"23514");for(const k of ["collection","non_music"])await rejected(db,"UPDATE provider_contents SET content_kind='"+k+"' WHERE id="+c1,"23514");});
  await test(11, async () => {await rollback(db,async()=>{await db.query("UPDATE provider_contents SET recording_id="+r1+", content_kind='single_recording',resolution_status='resolved' WHERE id="+c5);assert.equal(await count(db,"provider_contents","id="+c5+" AND recording_id="+r1+" AND resolution_status='resolved'"),1);assert.equal(await count(db,"provider_contents","id="+c4+" AND recording_id IS NULL AND content_kind='collection'"),1);});});
  await test(12, async () => {for(const mode of ["verified","inferred"])await rejected(db,"UPDATE work_artists SET verification_status='"+mode+"' WHERE work_id="+w2,"23514");});
  await test(13, async () => {await rejected(db,prov("NULL","NULL"),"23514");await rejected(db,prov(w1,r1),"23514");});
  await test(14, async () => {await rejected(db,prov(w1,"NULL"),"23505");assert.equal(await count(db,"catalog_provenance","work_id IN ("+w1+","+w2+") AND field_name='title'"),2);});
  await test(15, async () => {await rejected(db,"DELETE FROM metadata_sources WHERE id="+s1,"23001");await rejected(db,"DELETE FROM works WHERE id="+w1,"23001");});
  await test(16, async () => {await rejected(db,"DELETE FROM recordings WHERE id="+r1,"23514");});
  await test(17, async () => {await rollback(db,async()=>{
    await db.query("UPDATE provider_contents SET recording_id=NULL,resolution_status='unresolved',metadata_source_id=NULL,review_status='pending',reviewed_at=NULL,review_after=NULL WHERE recording_id="+r1);
    await db.query("DELETE FROM recordings WHERE id="+r1);
    assert.equal(await count(db,"recordings","id="+r1),0);
    assert.equal(await count(db,"recording_artists","recording_id="+r1),0);
    assert.equal(await count(db,"catalog_provenance","recording_id="+r1),0);
    assert.equal(await count(db,"provider_contents","id IN ("+c1+","+c2+") AND recording_id IS NULL"),2);
    for(const [table,id] of [["works",w1],["artists",a1],["metadata_sources",s1]])assert.equal(await count(db,table,"id="+id),1);
  });});
  await test(18, async () => {await atCommit([newJob,"INSERT INTO import_jobs (job_id,source) VALUES ("+j3+",'mock')"],false);
    assert.equal(await count(db,"jobs JOIN import_jobs ON id=job_id","id="+j3),1);
    await atCommit(["DELETE FROM import_jobs WHERE job_id="+j3,"DELETE FROM jobs WHERE id="+j3],false);});
  await test(19, async () => {await atCommit([newJob],true);assert.equal(await count(db,"jobs","id="+j3),0);});
  await test(20, async () => {await atCommit(["DELETE FROM import_jobs WHERE job_id="+j2],true);assert.equal(await count(db,"import_jobs","job_id="+j2),1);});
  await test(21, async () => {
    await rejected(db,"INSERT INTO jobs (id,type) VALUES ("+j3+",'analysis')","23514");
    await rejected(db,"UPDATE jobs SET status='completed',started_at=now(),finished_at=now() WHERE id="+j2,"23514");
    await rejected(db,"UPDATE jobs SET status='running' WHERE id="+j2,"23514");
  });
  await test(22, async () => {
    for(const parent of [missing,j3])await rejected(db,"INSERT INTO jobs (id,type,retry_of_job_id) VALUES ("+j3+",'import',"+parent+")","23514");
    await rejected(db,"UPDATE jobs SET retry_of_job_id=NULL WHERE id="+j2,"23514");
  });
  await test(23, async () => {for(const set of ["processed_count=1","total_records=-1","total_records=0,processed_count=1,duplicate_count=1","resolved_count=1"])await rejected(db,"UPDATE import_jobs SET "+set+" WHERE job_id="+j2,"23514");});
  await test(24, async () => {await rollback(db,async()=>{await db.query("UPDATE import_jobs SET total_records=4,processed_count=3,imported_count=2,duplicate_count=1,resolved_count=1,unresolved_count=1 WHERE job_id="+j2);assert.equal(await count(db,"import_jobs","job_id="+j2+" AND total_records=4 AND processed_count=3 AND imported_count=2 AND duplicate_count=1 AND failed_count=0 AND skipped_count=0 AND resolved_count=1 AND unresolved_count=1 AND ambiguous_count=0"),1);});});
  await test(25, async () => {
    for(const sql of ["INSERT INTO data_state VALUES (2,0,now())","UPDATE data_state SET data_version=-1","DELETE FROM data_state","TRUNCATE data_state"]) await rejected(db,sql,"23514");
    for(const sql of ["TRUNCATE data_state","ALTER TABLE works ADD COLUMN forbidden int","DELETE FROM data_state","SELECT * FROM _prisma_migrations"])await rejected(api,sql,"42501");
  });
  await test(26, async () => {
    const before = await snapshot(api);
    await rollback(db,async()=>{await changeCatalog(db);await assert.rejects(db.query("UPDATE works SET title=' ' WHERE id="+w1),{code:"23514"});});
    assert.deepEqual(await snapshot(api),before);
  });
  await test(27, async () => {
    const version=Number(await scalar(db,"SELECT data_version FROM data_state"));
    await api.query("BEGIN");
    try{await changeCatalog(api);await api.query("COMMIT");}catch(e){await api.query("ROLLBACK");throw e;}
    assert.equal(await scalar(db,"SELECT data_version FROM data_state"),version+1);
    assert.equal(await scalar(db,"SELECT title FROM works WHERE id="+w1),"Revised fixture");
    assert.equal(await scalar(db,"SELECT evidence_note FROM catalog_provenance WHERE work_id="+w1),"Revised evidence");
  });
  await test(28, async () => {
    assert.deepEqual(await structure(replay),expected);
    assert.deepEqual(await rows(replay,"SELECT id,data_version FROM data_state"),[{id:1,data_version:0}]);
    assert.equal(await count(replay,"_prisma_migrations","finished_at IS NOT NULL AND rolled_back_at IS NULL"),1);
    await rejected(replay,"DELETE FROM data_state","23514");
    await rejected(replay,"TRUNCATE import_jobs","23514");
    await rejected(replay,"UPDATE data_state SET data_version=-1","23514");
    await rejected(replay,"UPDATE data_state SET id=2","23514");
    await rejected(replay,newJob+"; SET CONSTRAINTS ALL IMMEDIATE","23514");
  });
  console.log(passed.length + "/28 passed");
}

try {
  await Promise.all([db.connect(), replay.connect(), api.connect()]);
  if (process.argv.includes("--verify-existing")) await verifyExisting();
  else await verifyFreshOrResume();
} finally {
  await Promise.allSettled([db.end(), replay.end(), api.end(), prisma.$disconnect()]);
}
