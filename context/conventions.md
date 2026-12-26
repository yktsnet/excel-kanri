# Conventions

## Python
- Follow PEP8. Add type annotations (mypy assumed).
- Put files under `app/`.
- Read external API keys and connection settings from `.env` (see `.env.example`).
- Keep `__init__.py` minimal.

## TypeScript / React
- Strict mode is on. No `any`.
- Put components under `src/components/`.
- Keep API clients in `src/api/`.

## Tailwind CSS / shadcn/ui
- Put shadcn/ui components under `src/components/ui/` (CLI default).
- Put custom components directly in `src/components/`.
- Write Tailwind classes directly in JSX. Do not create separate style files.
- The `cn()` utility lives in `src/lib/utils.ts` (standard shadcn/ui layout).

## Naming
- Python: snake_case (variables, functions), PascalCase (classes)
- TypeScript: camelCase (variables, functions), PascalCase (components, types)
- Files: snake_case for Python, PascalCase for TypeScript components, camelCase otherwise
