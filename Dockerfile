FROM python:3.13-slim@sha256:608ead88b4be5e5f73e861b3fc7cc07076c9565a907051140a252e4d7be36534 AS builder
WORKDIR /build
RUN echo 'setuptools==84.2.1 --hash=sha256:ca140b45d5325a9478f880e351484f62fef15f336462e449ca0c03c873d589c2' \
    | python -m pip install --disable-pip-version-check --no-cache-dir --require-hashes --only-binary=:all: -r /dev/stdin
COPY pyproject.toml README.md LICENSE ./
COPY src/forgehand/ src/forgehand/
RUN python -m pip install --no-build-isolation --no-index --no-deps --prefix=/install .

FROM python:3.13-slim@sha256:608ead88b4be5e5f73e861b3fc7cc07076c9565a907051140a252e4d7be36534
COPY --from=builder /install/ /usr/local/
LABEL org.opencontainers.image.source="https://github.com/BehaviorForge/forgehand" \
      org.opencontainers.image.licenses="MIT"
WORKDIR /work
USER 10001:10001
ENTRYPOINT ["python", "-I", "-B", "-m", "forgehand"]
CMD ["--help"]
