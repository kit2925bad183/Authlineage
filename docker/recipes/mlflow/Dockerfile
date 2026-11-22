# AuthLineage release recipe: MLflow tracking server (Flask) from the official PyPI release.
ARG BASE_IMAGE=authlineage/base:noble-py312
FROM ${BASE_IMAGE}
ARG APP_VERSION
RUN python3 -m venv /opt/app
# Offline install from a host-prepared, hashed wheelhouse passed as the named build context "wheels".
# The build itself runs with --network none, so the image contents depend only on these wheels.
COPY --from=wheels . /wheels
RUN /opt/app/bin/pip install --no-index --find-links /wheels "mlflow[auth]==${APP_VERSION}" && \
    /opt/app/bin/pip freeze > /opt/app/FREEZE.txt && sha256sum /wheels/* > /opt/app/WHEELS.sha256
RUN useradd -m -u 10001 app && mkdir -p /data && chown app /data
COPY auth.ini /opt/app/auth.ini
ENV MLFLOW_AUTH_CONFIG_PATH=/opt/app/auth.ini
USER app
WORKDIR /data
# MLFLOW_FLASK_SERVER_SECRET_KEY is supplied at run time by the sandbox (test-only value), not baked in.
EXPOSE 5000
CMD ["/opt/app/bin/mlflow", "server", "--host", "0.0.0.0", "--port", "5000", \
     "--backend-store-uri", "sqlite:////data/mlflow.db", "--app-name", "basic-auth", \
     "--workers", "1", "--allowed-hosts", "*"]
