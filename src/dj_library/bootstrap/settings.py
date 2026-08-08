from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="DJLIB_", env_file=".env", extra="ignore")

    database_url: str = "sqlite:///./data/dj_library.db"
    analyzer: str = "basic"
    default_batch_size: int = 250
    auto_create_schema: bool = True
    cors_origins: str = (
        "http://localhost:3000,http://localhost:5173,"
        "http://127.0.0.1:3000,http://127.0.0.1:5173"
    )
    export_dir: str = "./exports"
    api_host: str = "127.0.0.1"
    api_port: int = 8000
    jwt_secret: str = "dev-change-me-in-production-use-32-chars-min"
    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = 10080
    auth_password_salt: str = "djlib-dev-salt"
    spotify_client_id: str = ""
    spotify_client_secret: str = ""
    spotify_redirect_uri: str = "http://127.0.0.1:5173/sources/spotify/callback"
    soundnet_rapidapi_key: str = ""
    rapidapi_track_analysis_enabled: bool = False
    rapidapi_track_analysis_provider: str = "music_metrics"
    rapidapi_track_analysis_host: str = "spotify-audio-features-track-analysis.p.rapidapi.com"
    getsongbpm_api_key: str = ""
    getsongbpm_enabled: bool = True
    community_track_analysis_enabled: bool = True
    musicbrainz_user_agent: str = "dj-library-copilot/0.2 (local-first DJ library)"
    default_workspace_name: str = "Default"
    require_auth: bool = False
    enforce_plan_limits: bool = False
    spotify_import_run_sync: bool = True
    stripe_secret_key: str = ""
    stripe_webhook_secret: str = ""
    stripe_price_id_pro: str = ""
    stripe_trial_days: int = 14
    app_public_url: str = "http://localhost:5173"
    sentry_dsn: str = ""
    google_oauth_client_id: str = ""
    smtp_enabled: bool = False

    @property
    def effective_enforce_plan_limits(self) -> bool:
        return self.enforce_plan_limits or self.require_auth

    @property
    def parsed_cors_origins(self) -> list[str]:
        return [value.strip() for value in self.cors_origins.split(",") if value.strip()]
