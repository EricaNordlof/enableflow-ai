# Upload from mobile

Recommended GitHub repository:

```text
enableflow-ai
```

Upload the files inside this ZIP directly to the repository root.

Correct:

```text
README.md
app/
data/
docs/
tests/
Dockerfile
docker-compose.yml
render.yaml
requirements.txt
```

Avoid:

```text
EnableFlow_AI_Erica_Nordlof/
  enableflow-ai/
    README.md
```

## Render

Create a Web Service:

```text
Runtime: Docker
Branch: main
Root Directory: leave blank
```

Environment variables:

```text
AI_PROVIDER=demo
USE_QDRANT=false
```

The portfolio demo works without an AI API key.
