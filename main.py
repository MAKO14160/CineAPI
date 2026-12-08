
import os
import secrets

from pathlib import Path as FilePath
from fastapi import FastAPI, HTTPException, Depends, Request
from fastapi import Path, Query
from fastapi.responses import RedirectResponse
from fastapi.security import HTTPBearer
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from pydantic import BaseModel, Field, ConfigDict
from jwt.exceptions import InvalidTokenError
from sqlalchemy import func

from user_jwt import createToken, validateToken
from bd.database import Session, engine, Base
from models.movie import Movie as ModelMovie


ADMIN_EMAIL = os.getenv(
    "ADMIN_EMAIL", "admin@example.com"
)
ADMIN_PASSWORD = os.environ["ADMIN_PASSWORD"]


# Configuracion de FastAPI
app = FastAPI(
    title="CineAPI",
    description="API REST para la gestion de peliculas",
    version="2.0.0"
)


# Configuracion de CORS
origins = [
    "http://localhost:5500",
    "http://127.0.0.1:5500",
    "http://localhost:8000",
    "http://127.0.0.1:8000"
]

origins.extend(
    origin.strip()
    for origin in os.getenv("ALLOWED_ORIGINS", "").split(",")
    if origin.strip()
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=False,
    allow_methods=["GET", "POST", "PUT", "DELETE"],
    allow_headers=["Authorization", "Content-Type"]
)


# Crear las tablas
Base.metadata.create_all(bind=engine)


# Autenticacion JWT
class BearerJWT(HTTPBearer):

    async def __call__(self, request: Request):
        credentials = await super().__call__(request)

        try:
            data = validateToken(credentials.credentials)

            if data.get("email") != ADMIN_EMAIL:
                raise HTTPException(
                    status_code=403,
                    detail="Usuario no autorizado"
                )

            return data

        except InvalidTokenError:
            raise HTTPException(
                status_code=401,
                detail="Token invalido o expirado"
            )


auth = [Depends(BearerJWT())]


# Modelos Pydantic
class User(BaseModel):
    email: str
    password: str


class MovieInput(BaseModel):
    title: str = Field(min_length=3, max_length=100)
    overview: str = Field(min_length=5, max_length=500)
    year: int = Field(ge=1900, le=2100)
    rating: float = Field(ge=0, le=10)
    category: str = Field(min_length=3, max_length=30)


class Movie(MovieInput):
    model_config = ConfigDict(from_attributes=True)

    id: int


# Pagina principal
@app.get("/", tags=["inicio"])
def read_root():
    return RedirectResponse("/app/")


# Inicio de sesion
@app.post("/login", tags=["authentication"])
def login(user: User):

    email_ok = secrets.compare_digest(
        user.email.encode(),
        ADMIN_EMAIL.encode()
    )

    password_ok = secrets.compare_digest(
        user.password.encode(),
        ADMIN_PASSWORD.encode()
    )

    if email_ok and password_ok:

        token = createToken({
            "email": user.email
        })

        return {
            "token": token,
            "token_type": "bearer"
        }

    raise HTTPException(
        status_code=401,
        detail="Credenciales incorrectas"
    )


# Consultar peliculas
@app.get(
    "/movies",
    tags=["Movies"],
    response_model=list[Movie],
    dependencies=auth
)
def get_movies():

    with Session() as db:

        result = db.query(ModelMovie).order_by(
            ModelMovie.id
        ).all()

        return [
            Movie.model_validate(item)
            for item in result
        ]


# Consultar pelicula por ID
@app.get(
    "/movies/{id}",
    tags=["Movies"],
    response_model=Movie,
    dependencies=auth
)
def get_movie(id: int = Path(ge=1)):

    with Session() as db:

        result = db.get(ModelMovie, id)

        if result is None:
            raise HTTPException(
                status_code=404,
                detail="Pelicula no encontrada"
            )

        return Movie.model_validate(result)


# Consultar por categoria
@app.get(
    "/movies/",
    tags=["Movies"],
    response_model=list[Movie],
    dependencies=auth
)
def get_movies_by_category(
    category: str = Query(min_length=3, max_length=30)
):

    with Session() as db:

        result = db.query(ModelMovie).filter(
            func.lower(ModelMovie.category)
            == category.lower()
        ).all()

        return [
            Movie.model_validate(item)
            for item in result
        ]


# Registrar pelicula
@app.post(
    "/movies",
    tags=["Movies"],
    status_code=201,
    dependencies=auth
)
def create_movie(movie: MovieInput):

    with Session() as db:

        newMovie = ModelMovie(**movie.model_dump())

        db.add(newMovie)
        db.commit()
        db.refresh(newMovie)

        return {
            "message": "Pelicula registrada correctamente",
            "movie": Movie.model_validate(newMovie)
        }


# Actualizar pelicula
@app.put(
    "/movies/{id}",
    tags=["Movies"],
    dependencies=auth
)
def update_movie(id: int, movie: MovieInput):

    with Session() as db:

        result = db.get(ModelMovie, id)

        if result is None:
            raise HTTPException(
                status_code=404,
                detail="Pelicula no encontrada"
            )

        for key, value in movie.model_dump().items():
            setattr(result, key, value)

        db.commit()
        db.refresh(result)

        return {
            "message": "Pelicula actualizada correctamente",
            "movie": Movie.model_validate(result)
        }


# Eliminar pelicula
@app.delete(
    "/movies/{id}",
    tags=["Movies"],
    dependencies=auth
)
def delete_movie(id: int):

    with Session() as db:

        result = db.get(ModelMovie, id)

        if result is None:
            raise HTTPException(
                status_code=404,
                detail="Pelicula no encontrada"
            )

        db.delete(result)
        db.commit()

        return {
            "message": "Pelicula eliminada correctamente"
        }


# Publicar el frontend
frontend_dir = (
    FilePath(__file__).resolve().parent / "frontend"
)

app.mount(
    "/app",
    StaticFiles(directory=frontend_dir, html=True),
    name="frontend"
)
