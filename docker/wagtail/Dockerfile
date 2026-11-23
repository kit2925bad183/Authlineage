# Wagtail offline release build with verified wheelhouse
ARG BASE_IMAGE=authlineage/base:noble-py312
FROM ${BASE_IMAGE}

ARG APP_VERSION=6.3.5
RUN python3 -m venv /opt/app

# Offline install from named build context "wheels" with zero internet egress
COPY --from=wheels . /wheels
RUN /opt/app/bin/pip install --no-index --find-links /wheels "wagtail==${APP_VERSION}" && \
    /opt/app/bin/pip freeze > /opt/app/FREEZE.txt

USER sandbox
WORKDIR /site
EXPOSE 8000

HEALTHCHECK --interval=5s --timeout=3s --retries=3 \
  CMD python3 /opt/healthcheck.py 8000 /admin/login/ || exit 1

CMD ["/opt/app/bin/python", "manage.py", "runserver", "0.0.0.0:8000", "--noreload"]

