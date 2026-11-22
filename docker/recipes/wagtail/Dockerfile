# AuthLineage release recipe: Wagtail (Django) from the official PyPI release, with the stock project template.
ARG BASE_IMAGE=authlineage/base:noble-py312
FROM ${BASE_IMAGE}
ARG APP_VERSION
RUN python3 -m venv /opt/app
# Offline install from a host-prepared, hashed wheelhouse passed as the named build context "wheels".
# The build itself runs with --network none, so the image contents depend only on these wheels.
COPY --from=wheels . /wheels
RUN /opt/app/bin/pip install --no-index --find-links /wheels "wagtail==${APP_VERSION}" && \
    /opt/app/bin/pip freeze > /opt/app/FREEZE.txt && sha256sum /wheels/* > /opt/app/WHEELS.sha256
RUN useradd -m -u 10001 app && mkdir -p /site && chown app /site
USER app
WORKDIR /site
RUN /opt/app/bin/wagtail start alsite /site && /opt/app/bin/python manage.py migrate --noinput
EXPOSE 8000
CMD ["/opt/app/bin/python", "manage.py", "runserver", "0.0.0.0:8000", "--noreload"]
