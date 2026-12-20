import os
import uuid

os.environ.setdefault("DATABASE_URL", "postgresql://truthlens:truthlens_dev_pw@localhost:5432/truthlens_test")
os.environ.setdefault("JWT_SECRET", "test-secret-not-for-production")

import pytest
from fastapi.testclient import TestClient

from backend.main import app


@pytest.fixture(scope="session")
def client():
    with TestClient(app) as c:        # runs lifespan: create tables, seed references, load model
        yield c


def make_user(client, name="Test User"):
    email = f"{uuid.uuid4().hex[:10]}@example.com"
    r = client.post("/api/auth/register", json={"name": name, "email": email, "password": "S3cure-pass!"})
    assert r.status_code == 201, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}, r.json()["user"]


@pytest.fixture()
def user(client):
    return make_user(client)


@pytest.fixture()
def auth(user):
    return user[0]


SENSATIONAL = {
    "headline": "SHOCKING!!! You won't believe what the elite are hiding from you",
    "article_text": ("BREAKING: Wake up sheeple! The mainstream media is covering up the truth about Hillary and the "
                     "WikiLeaks emails. The elite do not want you to know this. Watch the video and share before it "
                     "gets banned!!! This explosive bombshell exposes the whole corrupt system and the traitors "
                     "behind it. Wake up America, the so-called experts are lying to you again about everything. "),
}
WIRE_STYLE = {
    "headline": "Senate committee schedules hearing on transportation funding bill",
    "article_text": ("WASHINGTON - A Senate committee said on Tuesday it will hold a hearing next week on a bill that "
                     "would fund road and bridge repairs over five years, according to a statement from the committee "
                     "chairman. Senator John Smith, a Republican, said the measure had support from both parties, while "
                     "Democratic Senator Jane Doe said she wanted more details on how states would receive money. "
                     "The Congressional Budget Office estimated the bill would cost about $50 billion, the senators "
                     "said. A vote in the full Senate is expected later this month, officials said. "),
}
