import os
from typing import Annotated

import bcrypt
from fastapi import Depends, FastAPI, HTTPException
from pydantic import BaseModel

from admin import router as admin_router
from auth import create_token, get_current_user, require_role
from database import applications, documents, users
from documents import UPLOAD_DIR
from documents import router as documents_router
from reviewer import router as reviewer_router

app = FastAPI()
app.include_router(documents_router)
app.include_router(reviewer_router)
app.include_router(admin_router)

@app.get("/")
def home():
    return {"message": "backend is running"}
class RegisterRequest(BaseModel):
    email: str
    password: str


@app.post("/register", status_code=201)
def register(data: RegisterRequest):
    email = data.email.strip().lower()
    if "@" not in email:
        raise HTTPException(status_code=400, detail="Please enter a valid email address")
    if len(data.password) < 8:
        raise HTTPException(status_code=400, detail="Password must be at least 8 characters")
    if users.find_one({"email": email}):
        raise HTTPException(status_code=409, detail="This email is already registered")

    admin_email = os.getenv("ADMIN_EMAIL", "").strip().lower()
    role = "admin" if admin_email and email == admin_email else "applicant"

    password_hash = bcrypt.hashpw(data.password.encode("utf-8"), bcrypt.gensalt())
    users.insert_one({"email": email, "password_hash": password_hash, "role": role})
    return {"message": "Account created"}

class LoginRequest(BaseModel):
    email: str
    password: str


@app.post("/login")
def login(data: LoginRequest):
    email = data.email.strip().lower()
    user = users.find_one({"email": email})
    if user is None or not bcrypt.checkpw(data.password.encode("utf-8"), user["password_hash"]):
        raise HTTPException(status_code=401, detail="Wrong email or password")

    token = create_token(email, user["role"])
    return {"access_token": token, "token_type": "bearer", "role": user["role"]}

CurrentUser = Annotated[dict, Depends(get_current_user)]
AdminUser = Annotated[dict, Depends(require_role("admin"))]
ApplicantUser = Annotated[dict, Depends(require_role("applicant"))]


@app.delete("/me")
def delete_my_account(user: ApplicantUser):
    """Delete the account and everything stored for it: applications, documents and uploaded files."""
    for document in documents.find({"owner": user["email"]}):
        if document.get("stored_name"):
            (UPLOAD_DIR / document["stored_name"]).unlink(missing_ok=True)
    documents.delete_many({"owner": user["email"]})
    applications.delete_many({"owner": user["email"]})
    users.delete_one({"email": user["email"]})
    return {"deleted": user["email"]}


@app.get("/me")
def me(user: CurrentUser):
    return user


@app.get("/admin/users")
def list_users(user: AdminUser):
    return [{"email": u["email"], "role": u["role"]} for u in users.find()]