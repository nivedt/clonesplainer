import json


def analyze(context: dict) -> dict:
    root_files = context.get("root_files", [])
    files = context.get("files", {})
    repo = context.get("repo", {})

    language = repo.get("language") or _detect_language(root_files, files)
    package_manager = _detect_package_manager(root_files, files)
    framework = _detect_framework(files, root_files)
    build_system = _detect_build_system(root_files, files)
    project_type = _detect_project_type(framework, root_files, files)
    entry_points = _detect_entry_points(root_files, language)
    important_folders = _detect_important_folders(context.get("root_dirs", []))
    technologies = _detect_technologies(root_files, files)

    return {
        "language": language,
        "framework": framework,
        "project_type": project_type,
        "package_manager": package_manager,
        "build_system": build_system,
        "entry_points": entry_points,
        "important_folders": important_folders,
        "technologies": technologies,
    }


def _detect_language(root_files, files):
    if "requirements.txt" in root_files or "pyproject.toml" in root_files:
        return "Python"
    if "package.json" in root_files:
        return "JavaScript/TypeScript"
    if "Cargo.toml" in root_files:
        return "Rust"
    if "go.mod" in root_files:
        return "Go"
    if "pom.xml" in root_files or "build.gradle" in root_files:
        return "Java"
    if "Gemfile" in root_files:
        return "Ruby"
    if "composer.json" in root_files:
        return "PHP"
    return "Unknown"


def _detect_package_manager(root_files, files):
    if "pnpm-lock.yaml" in root_files:
        return "pnpm"
    if "yarn.lock" in root_files:
        return "yarn"
    if "package-lock.json" in root_files:
        return "npm"
    if "package.json" in root_files:
        return "npm"
    if "pyproject.toml" in root_files:
        pkg = files.get("pyproject.toml", "")
        if "poetry" in pkg:
            return "poetry"
        if "uv" in pkg:
            return "uv"
        return "pip"
    if "requirements.txt" in root_files:
        return "pip"
    if "Cargo.toml" in root_files:
        return "cargo"
    if "go.mod" in root_files:
        return "go modules"
    if "Gemfile" in root_files:
        return "bundler"
    if "composer.json" in root_files:
        return "composer"
    return None


def _detect_framework(files, root_files):
    pkg = files.get("package.json", "")
    if pkg:
        try:
            deps = json.loads(pkg)
            all_deps = {**deps.get("dependencies", {}), **deps.get("devDependencies", {})}
        except Exception:
            all_deps = {}

        if "next" in all_deps:
            return "Next.js"
        if "@nuxt/core" in all_deps or "nuxt" in all_deps:
            return "Nuxt.js"
        if "@angular/core" in all_deps:
            return "Angular"
        if "svelte" in all_deps:
            return "Svelte" if "@sveltejs/kit" not in all_deps else "SvelteKit"
        if "vue" in all_deps:
            return "Vue"
        if "react" in all_deps:
            return "React"
        if "express" in all_deps:
            return "Express"
        if "@nestjs/core" in all_deps:
            return "NestJS"
        if "electron" in all_deps:
            return "Electron"

    pyproject = files.get("pyproject.toml", "") + files.get("requirements.txt", "")
    if "fastapi" in pyproject.lower():
        return "FastAPI"
    if "flask" in pyproject.lower():
        return "Flask"
    if "django" in pyproject.lower():
        return "Django"

    if "Cargo.toml" in root_files:
        cargo = files.get("Cargo.toml", "")
        if "tauri" in cargo.lower():
            return "Tauri"
        if "actix" in cargo.lower():
            return "Actix"
        if "axum" in cargo.lower():
            return "Axum"

    if "pom.xml" in root_files or "build.gradle" in root_files:
        content = files.get("pom.xml", "") + files.get("build.gradle", "")
        if "spring" in content.lower():
            return "Spring Boot"

    if "Gemfile" in root_files:
        gemfile = files.get("Gemfile", "")
        if "rails" in gemfile.lower():
            return "Rails"

    if "composer.json" in root_files:
        composer = files.get("composer.json", "")
        if "laravel" in composer.lower():
            return "Laravel"

    return None


def _detect_build_system(root_files, files):
    pkg = files.get("package.json", "")
    if pkg:
        try:
            data = json.loads(pkg)
            scripts = data.get("scripts", {})
            dev_deps = data.get("devDependencies", {})
            if "turbo" in dev_deps or "turbo.json" in root_files:
                return "TurboRepo"
            if "nx" in dev_deps or "nx.json" in root_files:
                return "Nx"
            if "vite" in dev_deps or "vite.config.ts" in root_files or "vite.config.js" in root_files:
                return "Vite"
            if "webpack" in dev_deps:
                return "Webpack"
        except Exception:
            pass
    if "Makefile" in root_files:
        return "Make"
    if "Cargo.toml" in root_files:
        return "Cargo"
    if "pom.xml" in root_files:
        return "Maven"
    if "build.gradle" in root_files:
        return "Gradle"
    return None


def _detect_project_type(framework, root_files, files):
    if framework in ("Next.js", "Nuxt.js", "Angular", "Svelte", "SvelteKit", "Vue", "React"):
        return "Frontend"
    if framework in ("Express", "NestJS", "FastAPI", "Flask", "Django", "Spring Boot", "Rails", "Laravel", "Actix", "Axum"):
        return "Backend"
    if framework in ("Electron", "Tauri"):
        return "Desktop"
    if "Dockerfile" in root_files or "docker-compose.yml" in root_files:
        return "Containerized Service"
    return "Library/Other"


def _detect_entry_points(root_files, language):
    candidates = {
        "Python": ["main.py", "app.py", "run.py", "server.py", "manage.py", "wsgi.py", "asgi.py"],
        "JavaScript/TypeScript": ["index.js", "index.ts", "server.js", "server.ts", "app.js", "app.ts"],
        "Go": ["main.go"],
        "Rust": ["main.rs"],
    }
    return [f for f in candidates.get(language, []) if f in root_files]


def _detect_important_folders(root_dirs):
    known = ["src", "app", "lib", "api", "components", "pages", "routes",
             "models", "controllers", "services", "utils", "tests", "docs", "scripts"]
    return [f for f in known if f in root_dirs]


def _detect_technologies(root_files, files):
    techs = []
    if "Dockerfile" in root_files or "docker-compose.yml" in root_files:
        techs.append("Docker")
    if ".github" in root_files:
        techs.append("GitHub Actions")
    pkg = files.get("package.json", "")
    if pkg:
        try:
            all_deps = {
                **json.loads(pkg).get("dependencies", {}),
                **json.loads(pkg).get("devDependencies", {}),
            }
            for name, tech in [
                ("tailwindcss", "Tailwind CSS"), ("prisma", "Prisma"), ("@prisma/client", "Prisma"),
                ("drizzle-orm", "Drizzle ORM"), ("@tanstack/react-query", "TanStack Query"),
                ("zustand", "Zustand"), ("redux", "Redux"), ("graphql", "GraphQL"),
                ("@trpc/server", "tRPC"), ("socket.io", "Socket.IO"),
                ("typescript", "TypeScript"), ("jest", "Jest"), ("vitest", "Vitest"),
            ]:
                if name in all_deps:
                    techs.append(tech)
        except Exception:
            pass
    pyproject = files.get("pyproject.toml", "") + files.get("requirements.txt", "")
    for name, tech in [
        ("sqlalchemy", "SQLAlchemy"), ("alembic", "Alembic"), ("celery", "Celery"),
        ("redis", "Redis"), ("pydantic", "Pydantic"), ("pytest", "pytest"),
    ]:
        if name in pyproject.lower():
            techs.append(tech)
    return techs
