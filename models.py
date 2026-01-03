from pydantic import BaseModel, Field

class UserDetails(BaseModel):
    PanNumber: str = Field(
        ..., 
        description="Permanent Account Number of the user",
        min_length=10,
        max_length=10,
        examples=["ABCDE1234F"]
    )
    AadhaarNumber: str = Field(
        ..., 
        description="Aadhaar Number of the user",
        min_length=12,
        max_length=12,
        examples=["123456789012"]
    )