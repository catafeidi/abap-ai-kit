# The kit's dev container image: the Ubuntu base plus your company's root certificates, if any.
# Behind a proxy that inspects TLS (Zscaler, Netskope, Palo Alto, ...) downloads fail with
# "x509: certificate signed by unknown authority" until the proxy's root certificate is trusted.
# Put it as PEM (*.crt) in local/certs/ of the kit: local/ is never committed. Without such a
# folder the image is the plain base image. Details: guidelines/devcontainer.md
FROM mcr.microsoft.com/devcontainers/base:ubuntu

# loca[l] is a wildcard, so that a missing local/ is no error; the Dockerfile is listed so that
# COPY always has a source. .dockerignore lets only local/certs/ through.
COPY .devcontainer/Dockerfile loca[l] /tmp/company-ca/
RUN find /tmp/company-ca -name '*.crt' -exec cp {} /usr/local/share/ca-certificates/ \; \
    && update-ca-certificates \
    && rm -rf /tmp/company-ca
