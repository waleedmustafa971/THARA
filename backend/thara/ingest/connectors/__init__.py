from thara.ingest.connectors.base import Connector
from thara.ingest.connectors.hdx import HDXConnector
from thara.ingest.connectors.others import (
    AcledApiConnector,
    ChirpsConnector,
    EarthdataConnector,
    FaostatBulkConnector,
    FewsNetFDWConnector,
    IPCApiConnector,
    WorldBankConnector,
)
from thara.registry.sources import DatasetSpec

CONNECTORS: dict[str, type[Connector]] = {
    "hdx": HDXConnector,
    "fewsnet_fdw": FewsNetFDWConnector,
    "worldbank": WorldBankConnector,
    "faostat_bulk": FaostatBulkConnector,
    "chirps": ChirpsConnector,
    "ipc_api": IPCApiConnector,
    "acled_api": AcledApiConnector,
    "earthdata": EarthdataConnector,
}


def get_connector(spec: DatasetSpec) -> Connector:
    return CONNECTORS[spec.connector](spec)
