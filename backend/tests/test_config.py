import pytest
from app.core.config import Settings

def test_cors_origins_comma_separated(monkeypatch):
    monkeypatch.setenv("CORS_ORIGINS", "https://my-app.vercel.app,https://other.com")
    monkeypatch.setenv("SUPABASE_URL", "test")
    monkeypatch.setenv("SUPABASE_ANON_KEY", "test")
    monkeypatch.setenv("SUPABASE_SERVICE_ROLE_KEY", "test")
    monkeypatch.setenv("SUPABASE_JWT_SECRET", "test")
    
    settings = Settings()
    assert settings.cors_origins == ["https://my-app.vercel.app", "https://other.com"]

def test_cors_origins_json_array(monkeypatch):
    monkeypatch.setenv("CORS_ORIGINS", '["https://my-app.vercel.app", "https://other.com"]')
    monkeypatch.setenv("SUPABASE_URL", "test")
    monkeypatch.setenv("SUPABASE_ANON_KEY", "test")
    monkeypatch.setenv("SUPABASE_SERVICE_ROLE_KEY", "test")
    monkeypatch.setenv("SUPABASE_JWT_SECRET", "test")
    
    settings = Settings()
    assert settings.cors_origins == ["https://my-app.vercel.app", "https://other.com"]

def test_cors_origins_empty_string(monkeypatch):
    monkeypatch.setenv("CORS_ORIGINS", "")
    monkeypatch.setenv("SUPABASE_URL", "test")
    monkeypatch.setenv("SUPABASE_ANON_KEY", "test")
    monkeypatch.setenv("SUPABASE_SERVICE_ROLE_KEY", "test")
    monkeypatch.setenv("SUPABASE_JWT_SECRET", "test")
    
    settings = Settings()
    assert settings.cors_origins == ["http://localhost:5173"]

def test_cors_origins_single_plain_origin(monkeypatch):
    monkeypatch.setenv("CORS_ORIGINS", "https://orbita-iq.vercel.app")
    monkeypatch.setenv("SUPABASE_URL", "test")
    monkeypatch.setenv("SUPABASE_ANON_KEY", "test")
    monkeypatch.setenv("SUPABASE_SERVICE_ROLE_KEY", "test")
    monkeypatch.setenv("SUPABASE_JWT_SECRET", "test")
    
    settings = Settings()
    assert settings.cors_origins == ["https://orbita-iq.vercel.app"]

def test_cors_origins_production_empty_raises(monkeypatch):
    monkeypatch.setenv("ENVIRONMENT", "production")
    monkeypatch.setenv("SUPABASE_URL", "test")
    monkeypatch.setenv("SUPABASE_ANON_KEY", "test")
    monkeypatch.setenv("SUPABASE_SERVICE_ROLE_KEY", "test")
    monkeypatch.setenv("SUPABASE_JWT_SECRET", "test")
    
    with pytest.raises(ValueError, match="CORS_ORIGINS must be explicitly set to real origins in production"):
        Settings()


def test_cors_origins_strips_trailing_slash(monkeypatch):
    monkeypatch.setenv("CORS_ORIGINS", "https://orbita-iq.vercel.app/, https://other.com/")
    monkeypatch.setenv("SUPABASE_URL", "test")
    monkeypatch.setenv("SUPABASE_ANON_KEY", "test")
    monkeypatch.setenv("SUPABASE_SERVICE_ROLE_KEY", "test")
    monkeypatch.setenv("SUPABASE_JWT_SECRET", "test")

    settings = Settings()
    assert settings.cors_origins == ["https://orbita-iq.vercel.app", "https://other.com"]


def test_rate_limit_response_includes_cors_headers(monkeypatch):
    from starlette.requests import Request
    from app import main as app_main

    monkeypatch.setattr(app_main.settings, "cors_origins", ["https://orbita-iq.vercel.app"])
    scope = {
        "type": "http",
        "method": "GET",
        "path": "/api/v1/auth/login",
        "headers": [(b"origin", b"https://orbita-iq.vercel.app")],
    }
    request = Request(scope)
    headers = app_main._cors_headers_for_request(request)
    assert headers["Access-Control-Allow-Origin"] == "https://orbita-iq.vercel.app"
    assert headers["Access-Control-Allow-Credentials"] == "true"
