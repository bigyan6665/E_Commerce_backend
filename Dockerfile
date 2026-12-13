# ----------------------------- Stage1 ------------------------------------
FROM python:3.12-slim AS build-stage
WORKDIR /src
COPY requirements.txt /src/
COPY alembic.ini /src/
COPY /alembic /src/alembic/
COPY /app /src/app/

# install build tools for system build libraries like psycopg2 becasue python:3.12-slim does not have it
RUN apt-get update \
    && apt-get upgrade -y --no-install-recommends \
    && apt-get install -y --no-install-recommends build-essential libpq-dev \
    && rm -rf /var/lib/apt/lists/*

RUN python -m venv .venv

# Adding the venv bin directory to the system PATH in both stages automatically activates the virtual environment
ENV PATH="/src/.venv/bin:$PATH"

RUN pip install -r requirements.txt




# ---------------------------- Stage2 ---------------------------------------------
FROM python:3.12-slim AS production-stage
WORKDIR /src
RUN useradd --create-home --uid 1000 appuser  
COPY --from=build-stage --chown=appuser:appuser /src/app /src/app/
COPY --from=build-stage --chown=appuser:appuser /src/alembic.ini /src/
COPY --from=build-stage --chown=appuser:appuser /src/alembic /src/alembic/
COPY --from=build-stage --chown=appuser:appuser /src/.venv /src/.venv/
ENV PATH="/src/.venv/bin:$PATH"

# install run time library for system build libraries like psycopg2 becasue python:3.12-slim does not have it
RUN apt-get update \
    && apt-get upgrade -y --no-install-recommends \
    && apt-get install -y --no-install-recommends libpq5 \
    && rm -rf /var/lib/apt/lists/*

USER appuser
EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]