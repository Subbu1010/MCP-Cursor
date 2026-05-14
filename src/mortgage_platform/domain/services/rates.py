from pydantic import BaseModel, Field

from mortgage_platform.infra.metadata_service import MetadataService


class InterestRateProduct(BaseModel):
    product_code: str
    description: str
    base_rate_apr: float | None = None
    initial_rate_apr: float | None = None


class InterestRateResponse(BaseModel):
    as_of: str
    products: list[InterestRateProduct]
    metadata_versions: dict[str, str] = Field(default_factory=dict)


class RateService:
    def __init__(self, metadata: MetadataService | None = None) -> None:
        self.metadata = metadata or MetadataService()

    def get_rates(self, region_code: str | None = None) -> InterestRateResponse:
        data, mv = self.metadata.interest_rates()
        products: list[InterestRateProduct] = []
        for p in data.get("products", []):
            products.append(
                InterestRateProduct(
                    product_code=p["product_code"],
                    description=p["description"],
                    base_rate_apr=p.get("base_rate_apr"),
                    initial_rate_apr=p.get("initial_rate_apr"),
                )
            )
        return InterestRateResponse(
            as_of=str(data.get("as_of", "")),
            products=products,
            metadata_versions={"interest_rate_sheet": mv},
        )
