from app.main import app
from sqlalchemy import StaticPool, create_engine
from sqlalchemy.orm import sessionmaker
from app.database.db import Base
from app.database.db import get_db
from fastapi.testclient import TestClient
import pytest
from app.database.models.user_models import User
from app.helper import hashPassword
import pytest

# NOTE: conftest.py: Special file to share fixtures across test files without importing them.
# NOTE: The test file name convention is important. pytest automatically discovers tests in files that start with test_ or end with _test.py.
# NOTE: For testing, separate test database can also be used instead of in-memory db.
TEST_DB_URL = "sqlite:///:memory:" 

# create sync engine
test_engine = create_engine(url=TEST_DB_URL,
                              echo=False,# disables 'Log generated SQL queries',
                              connect_args={"check_same_thread": False},  # Required for SQLite in-memory database,
                              poolclass=StaticPool  # SQLite in-memory databases are unique to each connection. To ensure that the same database is used across 
                                                    # multiple connections (which is necessary for testing), we use StaticPool. This ensures that the
                                                    # same connection is reused throughout the test session.
                              )


# create session factory
local_test_session = sessionmaker(bind=test_engine,
                                        expire_on_commit=False,  # Prevents errors when accessing attributes after commit
                                        autoflush=False #
)


# ============================================ pytest fixtures =====================================================
# session-scoped fixture that runs once for the entire test session to create and drop the test database tables.
@pytest.fixture(scope="session", autouse=True)
def create_test_db():
    Base.metadata.create_all(bind=test_engine)

    yield  # tests run here

    Base.metadata.drop_all(bind=test_engine)


@pytest.fixture # function-scoped fixture that is provided to each test function that requires it. It will be invoked once per test function.
def client():
    def get_test_db():
        with local_test_session() as session:
            yield session

    app.dependency_overrides[get_db] = get_test_db  # override the get_db dependency with the test database session for testing purposes
    c = TestClient(app)
    yield c # a dummy client for testing purposes
    app.dependency_overrides.clear() # clear the dependency overrides after the test is done to avoid affecting other tests

@pytest.fixture
def test_user():
    with local_test_session() as db:
        user = User(
            name="Test User",
            address="123 Test Street",
            email="login-test@example.com",
            contact="1234567890",
            password=hashPassword("test-password"),
            role="customer",
        )
        db.add(user)
        db.commit()
        db.refresh(user)

        try:
            yield user
        finally:
            db.delete(user)
            db.commit()
# ==========================================================================================================