# MLflow offline release build with verified wheelhouse
ARG BASE_IMAGE=authlineage/base:noble-py312
FROM ${BASE_IMAGE}

ARG APP_VERSION=3.10.1
RUN python3 -m venv /opt/app

# Offline install from named build context "wheels" with zero internet egress
COPY --from=wheels . /wheels
RUN /opt/app/bin/pip install --no-index --find-links /wheels "mlflow[auth]==${APP_VERSION}" && \
    /opt/app/bin/pip freeze > /opt/app/FREEZE.txt

USER sandbox
WORKDIR /data
EXPOSE 5000

HEALTHCHECK --interval=5s --timeout=3s --retries=3 \
  CMD python3 /opt/healthcheck.py 5000 /health || exit 1

CMD ["/opt/app/bin/mlflow", "server", "--host", "0.0.0.0", "--port", "5000", \
     "--backend-store-uri", "sqlite:////data/mlflow.db", "--app-name", "basic-auth", \
     "--workers", "1"]

