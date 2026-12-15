from thara.ingest.connectors.base import Connector
from thara.ingest.connectors.hdx import HDXConnector, OchaThreeWConnector
from thara.ingest.connectors.others import (
    AcledApiConnector,
    AsapConnector,
    ChirpsConnector,
    EarthdataConnector,
    FaostatBulkConnector,
    FewsNetCropConnector,
    FewsNetFDWConnector,
    IPCApiConnector,
    SudanShahidConnector,
    WorldBankConnector,
)
from thara.registry.sources import DatasetSpec

CONNECTORS: dict[str, type[Connector]] = {
    "hdx": HDXConnector,
    "ocha_3w": OchaThreeWConnector,
    "fewsnet_fdw": FewsNetFDWConnector,
    "fewsnet_crop": FewsNetCropConnector,
    "asap": AsapConnector,
    "worldbank": WorldBankConnector,
    "faostat_bulk": FaostatBulkConnector,
    "chirps": ChirpsConnector,
    "ipc_api": IPCApiConnector,
    "acled_api": AcledApiConnector,
    "earthdata": EarthdataConnector,
    "sudan_shahid": SudanShahidConnector,
}


def get_connector(spec: DatasetSpec) -> Connector:
    return CONNECTORS[spec.connector](spec)
