from dataclasses import dataclass

from sqlalchemy import Engine
from sqlalchemy.orm import sessionmaker

from dj_library.adapters.outbound.analysis.basic import BasicMetadataAnalyzer
from dj_library.adapters.outbound.analysis.librosa_analyzer import LibrosaAnalyzer
from dj_library.adapters.outbound.analysis.acousticbrainz import AcousticBrainzClient
from dj_library.adapters.outbound.analysis.composite import CompositeTrackAnalysisClient
from dj_library.adapters.outbound.analysis.getsongbpm import GetSongBPMClient
from dj_library.adapters.outbound.analysis.sha256_hasher import Sha256ContentHasher
from dj_library.adapters.outbound.analysis.rapidapi_track_analysis import (
    MusicMetricsTrackAnalysisClient,
    SoundNetClient,
    ThrottledTrackAnalysisClient,
)
from dj_library.adapters.outbound.exporters.m3u import M3uExporter
from dj_library.adapters.outbound.exporters.rekordbox_xml import RekordboxXmlExporter
from dj_library.adapters.outbound.persistence.database import (
    create_database_engine,
    create_schema,
    create_session_factory,
)
from dj_library.adapters.outbound.persistence.unit_of_work import SqlAlchemyUnitOfWorkFactory
from dj_library.adapters.outbound.sources.csv_manifest import CsvManifestSourceReader
from dj_library.adapters.outbound.sources.itunes_xml import ItunesXmlSourceReader
from dj_library.adapters.outbound.sources.local_folder import LocalFolderSourceReader
from dj_library.adapters.outbound.sources.m3u_playlist import M3uPlaylistSourceReader
from dj_library.adapters.outbound.sources.spotify_playlist import (
    SpotifyLikedSourceReader,
    SpotifyPlaylistSourceReader,
)
from dj_library.adapters.outbound.sources.rekordbox_xml import RekordboxXmlSourceReader

from dj_library.application.ports.external_analysis import ExternalTrackAnalysisPort

from .registry import AdapterRegistry
from .settings import Settings


@dataclass(slots=True)
class Container:
    settings: Settings
    engine: Engine
    session_factory: sessionmaker
    uow_factory: SqlAlchemyUnitOfWorkFactory
    default_workspace_id: int
    source_registry: AdapterRegistry
    analyzer_registry: AdapterRegistry
    exporter_registry: AdapterRegistry
    content_hasher: Sha256ContentHasher
    external_track_analysis: ExternalTrackAnalysisPort | None


def build_getsongbpm_client(settings: Settings) -> ExternalTrackAnalysisPort | None:
    if not settings.getsongbpm_enabled or not settings.getsongbpm_api_key:
        return None
    # Free tier: ~3,000 requests/hour
    return ThrottledTrackAnalysisClient(
        GetSongBPMClient(settings.getsongbpm_api_key),
        min_interval_seconds=1.2,
    )


def build_rapidapi_track_analysis_client(settings: Settings) -> ExternalTrackAnalysisPort | None:
    if not settings.rapidapi_track_analysis_enabled or not settings.soundnet_rapidapi_key:
        return None
    provider = (settings.rapidapi_track_analysis_provider or "music_metrics").strip().lower()
    if provider == "soundnet":
        inner = SoundNetClient(settings.soundnet_rapidapi_key)
    else:
        inner = MusicMetricsTrackAnalysisClient(
            settings.soundnet_rapidapi_key,
            rapidapi_host=settings.rapidapi_track_analysis_host or None,
        )
    return ThrottledTrackAnalysisClient(inner, min_interval_seconds=1.0)


def build_external_track_analysis_client(settings: Settings) -> ExternalTrackAnalysisPort | None:
    clients: list[ExternalTrackAnalysisPort] = []
    getsongbpm = build_getsongbpm_client(settings)
    if getsongbpm is not None:
        clients.append(getsongbpm)
    if settings.community_track_analysis_enabled:
        clients.append(
            AcousticBrainzClient(
                user_agent=settings.musicbrainz_user_agent,
            )
        )
    rapidapi = build_rapidapi_track_analysis_client(settings)
    if rapidapi is not None:
        clients.append(rapidapi)
    if not clients:
        return None
    return CompositeTrackAnalysisClient(clients)


def build_soundnet_client(settings: Settings) -> ExternalTrackAnalysisPort | None:
    return build_external_track_analysis_client(settings)


def build_container(settings: Settings | None = None) -> Container:
    settings = settings or Settings()
    engine = create_database_engine(settings.database_url)
    default_workspace_id = 1
    if settings.auto_create_schema:
        default_workspace_id = create_schema(engine, settings)
    session_factory = create_session_factory(engine)
    soundnet = build_soundnet_client(settings)
    return Container(
        settings=settings,
        engine=engine,
        session_factory=session_factory,
        default_workspace_id=default_workspace_id,
        uow_factory=SqlAlchemyUnitOfWorkFactory(
            session_factory,
            default_workspace_id,
            settings.effective_enforce_plan_limits,
        ),
        source_registry=AdapterRegistry(
            [
                LocalFolderSourceReader(),
                CsvManifestSourceReader(),
                M3uPlaylistSourceReader(),
                RekordboxXmlSourceReader(),
                ItunesXmlSourceReader(),
                SpotifyPlaylistSourceReader(soundnet=soundnet),
                SpotifyLikedSourceReader(soundnet=soundnet),
            ],
            "kind",
        ),
        analyzer_registry=AdapterRegistry(
            [BasicMetadataAnalyzer(), LibrosaAnalyzer()],
            "name",
        ),
        exporter_registry=AdapterRegistry(
            [RekordboxXmlExporter(), M3uExporter()],
            "format",
        ),
        content_hasher=Sha256ContentHasher(),
        external_track_analysis=soundnet,
    )
