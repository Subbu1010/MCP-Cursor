from fastapi import APIRouter

from mortgage_platform.domain.models.customer import CustomerListResponse, CustomerProfile
from mortgage_platform.infra.metadata_service import MetadataService

router = APIRouter(prefix="/customers", tags=["Customers"])
_meta = MetadataService()


@router.get("", response_model=CustomerListResponse)
async def list_customers() -> CustomerListResponse:
    data, mv = _meta.customers()
    customers = [CustomerProfile.model_validate(c) for c in data["sample_customers"]]
    return CustomerListResponse(customers=customers, metadata_versions={"customer_profile": mv})
