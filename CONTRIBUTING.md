# Contribuir

¡Gracias por querer mejorar el bot!

## Preparar el entorno

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# Linux/macOS: source .venv/bin/activate
pip install -r requirements-dev.txt
```

## Hacer un cambio

1. Crea una rama desde `main`: `git switch -c mi-cambio`.
2. Haz el cambio. Para añadir un comando, pon su texto en `bot/textos.py`,
   una entrada en `COMANDOS` de `bot/comandos.py` y una línea en la ayuda.
3. Comprueba que todo pasa:
   ```bash
   python -m unittest
   ruff check .
   ```
4. Abre un pull request. GitHub Actions ejecuta las mismas pruebas solo.

## Estilo

- Textos y comentarios en español.
- Los comentarios van pegados al `#`: `#así`, no `# así`.
  Por eso el proyecto usa `ruff check` pero no `ruff format`.

## Nunca

- Subir tu `.env`.
- Poner correos, contraseñas o Device IDs en el código, issues o pull requests.
