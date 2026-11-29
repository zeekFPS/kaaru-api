"""Le worker doit supprimer le message qu'il vient d'agreger.

Un `QueueMessage` d'azure.storage.queue ne porte pas de methode `delete` :
c'est le client qui supprime, en repassant le message recu. Si le worker croit
le contraire, rien n'est supprime, le message reapparait a chaque expiration de
la visibilite et le meme scan est recompte a chaque execution du job.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from typing import cast

from app import worker
from app.models import ScanEvent
from app.store import Repository, _DeletionHandle


@dataclass
class FakeMessage:
    """Imitations des objets renvoyes par le client de file Azure."""

    id: str
    content: str
    dequeue_count: int = 1


@dataclass
class FakeQueue:
    messages: list[FakeMessage]
    deleted: list[str] = field(default_factory=list)
    received_with: dict[str, object] = field(default_factory=dict)

    def receive_messages(self, **kwargs: object) -> list[FakeMessage]:
        self.received_with = kwargs
        batch, self.messages = self.messages, []
        return batch

    def delete_message(self, message: FakeMessage) -> None:
        self.deleted.append(message.id)


class FakeRepository:
    def __init__(self, queue: FakeQueue) -> None:
        self.queue = queue
        self.recorded: list[ScanEvent] = []
        self.kept: list[str] = []

    def dequeue_scans(self, max_messages: int = 16) -> list[tuple[object, ScanEvent]]:
        out: list[tuple[object, ScanEvent]] = []
        for message in self.queue.receive_messages(max_messages=max_messages):
            event = ScanEvent.model_validate_json(message.content)
            self.kept.append(message.id)
            out.append((_DeletionHandle(self.queue, message), event))
        return out

    def record_scan(self, event: ScanEvent) -> None:
        self.recorded.append(event)


def _message(identifier: str, slug: str = "abc1234") -> FakeMessage:
    event = ScanEvent(slug=slug, user_agent="curl/8.5.0")
    return FakeMessage(identifier, event.model_dump_json())


def test_a_plain_message_cannot_delete_itself() -> None:
    """Le piege d'origine : `getattr(message, "delete")` renvoie None."""

    message = _message("m-1")
    assert not hasattr(message, "delete")
    assert not hasattr(message, "delete_message")


def test_handle_deletes_through_the_client() -> None:
    queue = FakeQueue([_message("m-1")])
    message = queue.messages[0]

    handle = _DeletionHandle(queue, message)
    assert callable(handle)
    handle()

    assert queue.deleted == ["m-1"]


def test_worker_aggregates_then_deletes_each_message() -> None:
    queue = FakeQueue([_message("m-1"), _message("m-2", slug="zzz9999")])
    repo = FakeRepository(queue)

    processed = worker.run_once(cast(Repository, repo))

    assert processed == 2
    assert [event.slug for event in repo.recorded] == ["abc1234", "zzz9999"]
    assert queue.deleted == ["m-1", "m-2"]
    assert repo.kept == ["m-1", "m-2"], "aucun message ne doit rester dans la file"


def test_worker_keeps_the_message_when_aggregation_fails() -> None:
    """Un echec d'agregation ne doit pas perdre le scan : on ne supprime pas."""

    class FailingRepository(FakeRepository):
        def record_scan(self, event: ScanEvent) -> None:
            raise RuntimeError("table indisponible")

    queue = FakeQueue([_message("m-1")])
    repo = FailingRepository(queue)

    assert worker.run_once(cast(Repository, repo)) == 0
    assert queue.deleted == []
    assert repo.kept == ["m-1"]


def test_queue_payload_round_trip() -> None:
    """Le contenu de la file est le JSON du modele, relu tel quel."""

    message = _message("m-3", slug="qqq1111")
    event = ScanEvent.model_validate(json.loads(message.content))
    assert event.slug == "qqq1111"
    assert event.user_agent == "curl/8.5.0"
