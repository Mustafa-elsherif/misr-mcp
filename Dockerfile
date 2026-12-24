# The MCP server, ready for any client that starts servers as containers: docker run -i --rm misr
FROM python:3.13-slim AS build
WORKDIR /src
COPY pyproject.toml README.md LICENSE ./
COPY src ./src
RUN pip wheel --no-deps --wheel-dir /wheels .

FROM python:3.13-slim
RUN useradd --create-home --uid 10001 misr
COPY --from=build /wheels /wheels
RUN pip install --no-cache-dir /wheels/*.whl && rm -rf /wheels
USER misr
WORKDIR /home/misr
ENTRYPOINT ["misr"]
CMD ["serve"]
