# Multi-Language Test Repository

Sample repository containing all 7 AST-supported languages, unsupported languages/formats, rich cross-file imports, and edge cases.

## Supported Languages (AST-parsed)
- **Python (`.py`)** — `python_app/` (nested `subpkg/deep/validator.py`, `routes.py` fan-out, dot-notation imports, duplicate imports, circular cycle `auth.py` ↔ `service.py`)
- **JavaScript (`.js`)** — `js_app/` (`router.js` -> `api.js` -> `utils.js`, `config.js`, `helpers.js`; ES6 imports/exports, CommonJS `require`, side-effect import)
- **TypeScript (`.ts`)** — `ts_app/` (`index.ts` -> `service.ts` -> `auth_controller.ts` -> `types.ts`, cross-language imports into `../js_app/api` and `../js_app/helpers`)
- **Java (`.java`)** — `java_app/` (`Application.java` -> `AuthController.java` -> `UserService.java` -> `Repository.java`)
- **Go (`.go`)** — `go_app/` (`main.go` -> `handler.go`, `service.go`, `models.go`)
- **PHP (`.php`)** — `php_app/` (`bootstrap.php` -> `Controller.php` -> `AuthManager.php` -> `Contracts.php`, `helpers.php`)
- **Ruby (`.rb`)** — `ruby_app/` (`app.rb` -> `auth_service.rb` -> `user.rb` -> `logger.rb`)

## Unsupported Languages & Non-AST Files (`other_languages/`)
- Rust (`main.rs`), C++ (`main.cpp`, `math_utils.h`), C# (`Program.cs`), Kotlin (`Main.kt`)
- SQL (`schema.sql`), Shell (`deploy.sh`), HTML (`index.html`), CSS (`styles.css`), JSON (`package.json`), YAML (`config.yaml`)
- React (`Button.jsx`, `App.tsx` — known in `language_detector` and `converter`, but NOT in `SUPPORTED_LANGUAGES`)
- `Dockerfile` (no extension), `notes.xyz` (unknown extension)

## Edge Cases
- `edge_cases/empty.py` — 0-byte empty file
- `edge_cases/broken_syntax.py` — intentional Python `SyntaxError` (tests per-file error isolation)
- `edge_cases/dup_imports_and_constants.py` — duplicate/aliased `os` imports, constants only (no classes/functions)
- `edge_cases/self_ref.py` — self-import edge case
- `edge_cases/missing_imports.py` — imports pointing to non-existent modules
- `edge_cases/standalone_unicode.py` — no imports, Unicode strings/emoji, multiple classes & methods
- `edge_cases/async_and_nested.py` — `async def`, `from . import empty` (`node.module is None`), nested `def`, class methods
- `edge_cases/copy.py` — triggers `converter.py` `str.rstrip('.py')` corruption (`edge_cases.co`)
- `edge_cases/js_comments_and_strings.js` — commented-out imports & classes/functions inside string literals
- `edge_cases/ts_edge_cases.ts` — `export default` class/function & commented-out imports
- `edge_cases/go_edge_cases.go` — commented-out Go imports/structs/funcs
- `edge_cases/php_edge_cases.php` — commented-out imports & trait `use` inside class
- `edge_cases/JavaEdgeCase.java` — commented-out Java import/class & constructor
- `edge_cases/ruby_edge_cases.rb` — commented-out Ruby require/class/def & nested `module Outer / class Inner`
- `js_app/helpers.js` vs `php_app/helpers.php` — stem collision across languages
- Ignored directories containing source files: `node_modules/`, `dist/`, `venv/lib/site-packages/`, `build/`, `.hidden_cache/`
