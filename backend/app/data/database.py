from sqlmodel import SQLModel, Session, create_engine

from backend.config import settings

_engine = None


def get_engine():
    global _engine
    if _engine is None:
        is_sqlite = settings.DATABASE_URL.startswith("sqlite")
        kwargs = {}
        if is_sqlite:
            kwargs = {"connect_args": {"check_same_thread": False}}
        _engine = create_engine(settings.DATABASE_URL, **kwargs)
    return _engine


def get_session():
    with Session(get_engine()) as session:
        yield session


def init_db():
    import backend.app.data.models  # noqa: F401 — registers tables with SQLModel metadata
    engine = get_engine()
    SQLModel.metadata.create_all(engine)
    if settings.SEED_DATA:
        from backend.app.data.seed import seed_if_empty
        seed_if_empty(engine)

    # Generate embeddings for any products missing them, then load the index
    from backend.app.services.embeddings import (
        generate_product_embeddings,
        get_product_index,
    )
    with Session(engine) as session:
        generate_product_embeddings(session)
    with Session(engine) as session:
        get_product_index().load(session)

    # Generate policy chunk embeddings, then load the policy index
    from backend.app.services.policy_rag import (
        generate_policy_embeddings,
        get_policy_index,
    )
    with Session(engine) as session:
        generate_policy_embeddings(session)
    with Session(engine) as session:
        get_policy_index().load(session)
