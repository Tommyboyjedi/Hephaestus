from __future__ import annotations

from dataclasses import dataclass

from hephaestus.data_classes.architecture.consumer_site import ConsumerSite


@dataclass(frozen=True)
class Binding:
    implementation: str
    port: str
    consumer_module: str
    receiver: str
    annotation_sites: tuple[str, ...]
    additional_consumers: tuple[ConsumerSite, ...] = ()
