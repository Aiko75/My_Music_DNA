class CatalogError(Exception):
    """A domain error whose public representation contains no database details."""

    def __init__(self, code: str) -> None:
        super().__init__(code)
        self.code = code


PUBLIC_ERRORS = {
    "INVALID_INPUT": (400, "Request data is invalid."),
    "NOT_FOUND": (404, "Catalog entity was not found."),
    "IDENTITY_CONFIRMATION_REQUIRED": (409, "Confirm that this entity is distinct."),
    "CONFLICT": (409, "The request conflicts with current catalog data."),
    "SERVICE_UNAVAILABLE": (503, "Catalog is temporarily unavailable."),
}
