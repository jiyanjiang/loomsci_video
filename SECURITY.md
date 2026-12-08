# Security

This is a local rendering pipeline. Do not expose an unauthenticated web
service around it.

- Never commit `.env`, API keys, bot tokens, or private source PDFs.
- Treat LLM output as untrusted data; it is validated against a schema and
  cannot execute code.
- SVG assets are validated for script/image/foreignObject/external references.
- Reports of a bypass should include the input and the validator output.
