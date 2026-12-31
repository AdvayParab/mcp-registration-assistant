from fastapi import FastAPI
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from manager import RegistrationManager

app = FastAPI(
    title="Registration API",
    description="Local demo API. Use fictional data only; no authentication.",
)
manager = RegistrationManager()


class AddRegistrationRequest(BaseModel):
    name: str
    email: str
    dob: str


@app.get("/")
def root():
    return {"message": "Registration API", "docs": "/docs"}


@app.post("/add_registration", status_code=201)
def add_registration_http(request: AddRegistrationRequest):
    result = manager.add_registration(request.name, request.email, request.dob)
    if not result["success"]:
        status = 409 if result["error"] == "Email already registered" else 400
        return JSONResponse(status_code=status, content=result)
    return result


@app.get("/get_all_registrations")
def get_all_registrations_http():
    return manager.get_all_registrations()


@app.get("/health")
def health_check():
    return {"status": "healthy", "service": "Registration API"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8000)
