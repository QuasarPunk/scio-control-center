import os
import secrets
from pathlib import Path

from flask import Flask, abort, redirect, render_template, request, send_file, session, url_for

from app.services import files, launcher, system
from app.services.settings import elevated, load
from app.services.platform_detection import bounded

ROOT = Path(__file__).resolve().parents[1]
ORIGIN = "http://127.0.0.1:8080"


def create_app(config_path=None):
    app = Flask(__name__)
    app.secret_key = secrets.token_bytes(32)
    app.config.update(SESSION_COOKIE_SAMESITE="Strict", MAX_CONTENT_LENGTH=4096)
    settings, roots = load(ROOT, config_path)
    preferences = settings.get("preferred_apps", {})
    default = next(iter(roots), None)
    app.config["SHARED_DIRECTORY"] = roots.get(default)

    def location():
        name = request.args.get("ubicacion", default)
        if name is not None and name not in roots:
            abort(404)
        return name, roots.get(name)

    @app.before_request
    def validate_request():
        if request.host != "127.0.0.1:8080":
            abort(400)
        origin = request.headers.get("Origin")
        if origin is not None and origin != ORIGIN:
            abort(403)
        if request.method == "POST":
            token = session.get("csrf")
            submitted = request.form.get("csrf", "")
            if origin != ORIGIN or not token or not secrets.compare_digest(token.encode("ascii"), submitted.encode("utf-8")):
                abort(403)

    @app.after_request
    def security_headers(response):
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'"
        )
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Referrer-Policy"] = "same-origin"
        response.headers["Cache-Control"] = "no-store"
        return response

    @app.context_processor
    def context():
        if "csrf" not in session:
            session["csrf"] = secrets.token_hex(32)
        return {"csrf": session["csrf"], "launch_message": session.pop("launch_message", None),
                "launch_section": session.pop("launch_section", None)}

    @app.get("/archivos")
    @app.get("/")
    def home():
        path = request.args.get("ruta", "")
        name, shared = location()
        entries = None
        if shared:
            try:
                files.parts(path)
            except ValueError:
                abort(404)
            if not path or launcher.accessible(shared):
                entries = bounded(("listing", shared, path), lambda: files.listing(shared, path), 1)
        if path and entries is None:
            abort(404)
        network_shortcut = name in settings.get("directories", {})
        availability = launcher.get_available_apps(shared, preferences)
        options = {"config": settings} if "dorsett" in settings else {}
        data = system.snapshot(detail=True, **options)
        actions = launcher.ACTIONS.copy()
        if data["Plataforma"] == "Windows":
            actions["terminal"] = ("PowerShell", ())
        actions["samba"] = ("Recursos de red" if network_shortcut or not name else name, ())
        network_reason = launcher.unavailable("samba", None, preferences) if network_shortcut else availability["samba"]
        return render_template("home.html", data=data, alias=settings.get("alias"),
                               network_reason=network_reason, panel=settings.get("panel", {}), roots=roots, selected=name,
                               location_id=name if name != default else None,
                               shares=settings.get("shares", {}),
                               entries=entries, path=path, parent=path.rpartition("/")[0],
                               actions=actions, availability=availability, links=launcher.LINKS,
                               services=system.UNITS if data["Plataforma"] in ("Linux", "Dorsett") else ())

    @app.get("/salud")
    def health():
        return {"service": "scio"}

    @app.get("/sistema")
    def system_page():
        return redirect(url_for("home", _anchor="sistema"))

    @app.get("/asistente")
    def assistant_page():
        return redirect(url_for("home", _anchor="asistente"))

    @app.get("/lanzador")
    def launcher_page():
        return redirect(url_for("home", _anchor="acciones"))

    @app.post("/lanzar/<action>")
    def launch(action):
        if action not in launcher.ACTIONS:
            abort(404)
        if "path" in request.form:
            abort(400)
        name, shared = location()
        if action == "samba" and name in settings.get("directories", {}) and request.form.get("return_to") != "files":
            shared = None
        args = (preferences,) if preferences else ()
        session["launch_message"] = (
            launcher.launch(action, shared, *args) or "Se solicitó la apertura en este equipo."
        )
        section = "archivos" if action == "samba" and request.form.get("return_to") == "files" else "acciones"
        session["launch_section"] = section
        return redirect(url_for("home", ubicacion=name if name != default else None, _anchor=section), code=303)

    @app.get("/descarga")
    def download():
        path = request.args.get("ruta", "")
        _, shared = location()
        if not shared or not launcher.accessible(shared):
            abort(404)
        try:
            with files.opened(shared, path, directory=False) as stream:
                attachment = os.fdopen(os.dup(stream.fileno()), "rb")
        except (ValueError, OSError):
            abort(404)
        try:
            response = send_file(attachment, mimetype="application/octet-stream", as_attachment=True,
                                 download_name=path.rsplit("/", 1)[-1], conditional=False)
            response.content_length = os.fstat(attachment.fileno()).st_size
            return response
        except Exception:
            attachment.close()
            raise

    return app


def main():
    if elevated():
        raise SystemExit("Ejecuta Scio con tu usuario gráfico, sin privilegios de administrador o root.")
    from waitress import serve
    serve(create_app(), host="127.0.0.1", port=8080, clear_untrusted_proxy_headers=True)


if __name__ == "__main__":
    main()


