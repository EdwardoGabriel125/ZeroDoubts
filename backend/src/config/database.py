import os
from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker

# URL de conexão com o PostgreSQL
# Se estiver rodando via Docker Compose, use "db" no lugar de "localhost"
DATABASE_URL = os.getenv(
    "DATABASE_URL", "postgresql://postgres:postgres@db:5432/zerodoubts_db"
)

# SQLAlchemy 2.1 usa psycopg (v3) em URLs "postgresql://". Como o projeto usa
# psycopg2-binary, força o driver correto quando o usuário não especificou um.
if DATABASE_URL.startswith("postgresql://"):
    DATABASE_URL = DATABASE_URL.replace("postgresql://", "postgresql+psycopg2://", 1)

# Cria a engine de conexão do SQLAlchemy 2.0
engine = create_engine(DATABASE_URL)

# Cria a fábrica de sessões para interagir com o banco
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Base declarativa para criar os models (tabelas)
Base = declarative_base()


# Função de dependência para injetar a sessão do banco nas rotas do FastAPI
def get_db():
  db = SessionLocal()
  try:
    yield db
  finally:
    db.close()