# Farmacia — Sistema de Inventario de Medicamentos

Sistema web desarrollado con FastAPI, PostgreSQL y Jinja2.

## Tecnologías
- Python 3 + FastAPI
- PostgreSQL + SQLModel
- Jinja2 + HTML/CSS

## Instalación
bash
python3 -m venv venv
source venv/bin/activate
pip install fastapi uvicorn sqlmodel psycopg2-binary jinja2
uvicorn main:app --reload

