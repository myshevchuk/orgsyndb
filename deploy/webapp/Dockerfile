# Build from the repository root and serve the lab on port 8000.
FROM fedora:44

RUN dnf install -y --setopt=install_weak_deps=False python3 uv \
    && dnf clean all \
    && useradd --uid 1000 --user-group --create-home orgsyndb

# The locked dependencies, without the development ones, in a virtual
# environment outside the source tree, on Fedora's Python.
ENV UV_PROJECT_ENVIRONMENT=/opt/orgsyndb/venv \
    UV_PYTHON_DOWNLOADS=never \
    UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    PATH=/opt/orgsyndb/venv/bin:$PATH \
    PYTHONUNBUFFERED=1
WORKDIR /opt/orgsyndb/app
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev --no-cache

# Dockerfile.dockerignore admits the application's code alone, which
# lands beside the project file.
COPY src/ ./
# collectstatic needs settings but no database.
RUN ORGSYNDB_SECRET_KEY=collectstatic ORGSYNDB_ALLOWED_HOSTS=localhost \
    python manage.py collectstatic --noinput

USER orgsyndb
EXPOSE 8000
# Pending migrations first, then the demo data, which only an empty
# database with ORGSYNDB_DEMO=true receives, then the application.
CMD ["sh", "-c", "python manage.py migrate --noinput \
&& python manage.py demo_data --if-empty \
&& exec gunicorn \
orgsyndb.wsgi --bind 0.0.0.0:8000 --workers 3"]
