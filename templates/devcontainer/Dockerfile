# The project's dev container image: the Ubuntu base plus your company's root certificates, if any.
# Behind a proxy that inspects TLS (Zscaler, Netskope, Palo Alto, ...) downloads fail with
# "x509: certificate signed by unknown authority" until the proxy's root certificate is trusted.
# Put it as PEM (*.crt) in .devcontainer/certs/ (that folder ignores its own content in Git), or
# copy it from the kit: scripts/setup-container.ps1 saves it to <kit>/local/certs/.
# Details: guidelines/devcontainer.md in the kit.
FROM mcr.microsoft.com/devcontainers/base:ubuntu

# cert[s] is a wildcard, so that a missing certs/ folder is no error; the Dockerfile is listed so
# that COPY always has a source.
COPY Dockerfile cert[s] /tmp/company-ca/
RUN find /tmp/company-ca -name '*.crt' -exec cp {} /usr/local/share/ca-certificates/ \; \
    && update-ca-certificates \
    && rm -rf /tmp/company-ca
