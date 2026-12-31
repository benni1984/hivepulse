import uuid
from datetime import date

from sqlalchemy import (
    Boolean, CheckConstraint, Column, Date, DateTime, Float, ForeignKey,
    Integer, LargeBinary, String, Text, JSON, UniqueConstraint, Enum as SAEnum, event, false
)
from sqlalchemy.orm import backref, object_session, relationship

from app.database import Base
from app.clock import now_utc


def _uuid():
    return str(uuid.uuid4())


class Versioned:
    """What an app that edits offline needs to notice that somebody else was there first:
    `version` goes up with every change. See "Offline Sync" in the API contract."""
    version = Column(Integer, nullable=False, default=1, server_default="1")
    updated_at = Column(DateTime, default=now_utc, nullable=True)


@event.listens_for(Versioned, "before_update", propagate=True)
def _next_version(mapper, connection, target):
    # A flush also visits objects whose columns did not change, a parent that gained a child
    # for one; those keep their version.
    if object_session(target).is_modified(target, include_collections=False):
        target.version = (target.version or 1) + 1
        target.updated_at = now_utc()


class User(Base):
    __tablename__ = "users"

    id = Column(String, primary_key=True, default=_uuid)
    email = Column(String, unique=True, nullable=False, index=True)
    # Absent for accounts that only ever signed in with Apple or Google.
    hashed_password = Column(String, nullable=True)
    # The provider's subject identifier. Stable for the same person and app, unlike the
    # address, which Apple will happily hide behind a relay.
    apple_sub = Column(String, nullable=True, unique=True, index=True)
    google_sub = Column(String, nullable=True, unique=True, index=True)
    # What Apple needs back when the account is deleted. The client ID is stored with it
    # because a token is bound to the app that obtained it: bundle ID on the iPhone, Services
    # ID in the browser. Never sent to a client.
    apple_refresh_token = Column(String, nullable=True)
    apple_token_client_id = Column(String, nullable=True)
    name = Column(String, nullable=False)
    locale = Column(SAEnum("en", "fr", "de", "es", "pl", name="locale_enum"), default="en")
    is_admin = Column(Boolean, default=False, nullable=False)
    is_supporter = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime, default=now_utc)
    # Inspection reminder preferences
    reminder_enabled = Column(Boolean, default=True, nullable=False)
    reminder_interval_days = Column(Integer, default=7, nullable=False)
    reminder_season_start = Column(Integer, default=4, nullable=False)  # April
    reminder_season_end = Column(Integer, default=8, nullable=False)    # August
    reminder_email_enabled = Column(Boolean, default=False, nullable=False)
    push_token_apns = Column(String, nullable=True)
    push_token_fcm = Column(String, nullable=True)
    # When the last inspection reminder went out, so that nobody gets two for one morning (#768).
    reminded_at = Column(DateTime, nullable=True)
    # Where the beekeeper keeps bees, for the beekeeper's year (see "Beekeeping Year" in the API contract).
    # The postal code is looked up once; only the position is used afterwards.
    country = Column(String(2), nullable=True)
    postal_code = Column(String(20), nullable=True)
    region_latitude = Column(Float, nullable=True)
    region_longitude = Column(Float, nullable=True)
    # Days by hand on top of what the position says: a mountain valley, a sheltered garden.
    region_adjust_days = Column(Integer, default=0, nullable=False, server_default="0")

    @property
    def has_password(self) -> bool:
        """False for an account created through Apple or Google, which never had one."""
        return self.hashed_password is not None

    refresh_tokens = relationship("RefreshToken", back_populates="user", cascade="all, delete-orphan")
    apiaries = relationship("Apiary", back_populates="user", cascade="all, delete-orphan")
    field_definitions = relationship("FieldDefinition", back_populates="user", cascade="all, delete-orphan")
    qr_batches = relationship("QrBatch", back_populates="user", cascade="all, delete-orphan")


class PasswordResetToken(Base):
    __tablename__ = "password_reset_tokens"

    id         = Column(String, primary_key=True, default=_uuid)
    user_id    = Column(String, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    token      = Column(String, unique=True, nullable=False, index=True)
    expires_at = Column(DateTime, nullable=False)
    used_at    = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=now_utc)

    user = relationship("User")


class RefreshToken(Base):
    __tablename__ = "refresh_tokens"

    id = Column(String, primary_key=True, default=_uuid)
    user_id = Column(String, ForeignKey("users.id"), nullable=False)
    token = Column(String, unique=True, nullable=False, index=True)
    expires_at = Column(DateTime, nullable=False)
    revoked = Column(Boolean, default=False)

    user = relationship("User", back_populates="refresh_tokens")


class RateLimitHit(Base):
    """One row per request against a rate-limited bucket (e.g. 'login:1.2.3.4').

    Backed by the database rather than in-process memory because the backend
    runs as stateless Vercel serverless functions — an in-memory counter would
    reset (or simply not be shared) between invocations and provide no real
    protection.
    """
    __tablename__ = "rate_limit_hits"

    id = Column(String, primary_key=True, default=_uuid)
    bucket_key = Column(String, nullable=False, index=True)
    created_at = Column(DateTime, default=now_utc, index=True)


class Apiary(Versioned, Base):
    __tablename__ = "apiaries"

    id = Column(String, primary_key=True, default=_uuid)
    user_id = Column(String, ForeignKey("users.id"), nullable=False, index=True)
    name = Column(String, nullable=False)
    description = Column(Text, nullable=True)
    latitude = Column(Float, nullable=True)
    longitude = Column(Float, nullable=True)
    address = Column(String, nullable=True)
    is_public = Column(Boolean, default=False, nullable=False)
    city_name = Column(String, nullable=True)
    city_latitude = Column(Float, nullable=True)
    city_longitude = Column(Float, nullable=True)
    created_at = Column(DateTime, default=now_utc)

    user = relationship("User", back_populates="apiaries")
    hives = relationship("Hive", back_populates="apiary")
    field_definitions = relationship("FieldDefinition", back_populates="apiary", cascade="all, delete-orphan")


class FieldDefinition(Versioned, Base):
    __tablename__ = "field_definitions"

    id = Column(String, primary_key=True, default=_uuid)
    user_id = Column(String, ForeignKey("users.id"), nullable=False)
    apiary_id = Column(String, ForeignKey("apiaries.id"), nullable=True)
    scope = Column(SAEnum("user", "apiary", name="field_scope_enum"), nullable=False)
    target = Column(SAEnum("hive", "inspection", name="field_target_enum"), nullable=False)
    name = Column(String, nullable=False)
    type = Column(SAEnum("text", "number", "boolean", "date", "select", name="field_type_enum"), nullable=False)
    options = Column(JSON, default=list)
    required = Column(Boolean, default=False)
    default_value = Column(JSON, nullable=True)
    sort_order = Column(Integer, default=0)

    user = relationship("User", back_populates="field_definitions")
    apiary = relationship("Apiary", back_populates="field_definitions")


class QrBatch(Base):
    __tablename__ = "qr_batches"

    id = Column(String, primary_key=True, default=_uuid)
    user_id = Column(String, ForeignKey("users.id"), nullable=False)
    count = Column(Integer, nullable=False)
    created_at = Column(DateTime, default=now_utc)

    user = relationship("User", back_populates="qr_batches")
    tokens = relationship("QrToken", back_populates="batch", cascade="all, delete-orphan")


class QrToken(Base):
    __tablename__ = "qr_tokens"

    token = Column(String, primary_key=True, default=_uuid)
    batch_id = Column(String, ForeignKey("qr_batches.id"), nullable=False)
    user_id = Column(String, ForeignKey("users.id"), nullable=False)

    batch = relationship("QrBatch", back_populates="tokens")
    hive = relationship("Hive", back_populates="qr_token_rel", uselist=False)


class Hive(Versioned, Base):
    __tablename__ = "hives"

    id = Column(String, primary_key=True, default=_uuid)
    qr_token = Column(String, ForeignKey("qr_tokens.token"), unique=True, nullable=False)
    apiary_id = Column(String, ForeignKey("apiaries.id"), nullable=False, index=True)
    user_id = Column(String, ForeignKey("users.id"), nullable=False)
    name = Column(String, nullable=False)
    hive_type = Column(
        SAEnum("langstroth", "dadant", "top_bar", "warre", "other", name="hive_type_enum"),
        default="langstroth"
    )
    latitude = Column(Float, nullable=True)
    longitude = Column(Float, nullable=True)
    acquisition_date = Column(Date, nullable=True)
    notes = Column(Text, nullable=True)
    custom_fields = Column(JSON, default=dict)
    initialized_at = Column(DateTime, default=now_utc)
    created_at = Column(DateTime, default=now_utc)

    apiary = relationship("Apiary", back_populates="hives")
    qr_token_rel = relationship("QrToken", back_populates="hive")
    inspections = relationship("Inspection", back_populates="hive", cascade="all, delete-orphan")
    moves = relationship("HiveMove", back_populates="hive", cascade="all, delete-orphan")

    @property
    def last_inspection_at(self):
        if not self.inspections:
            return None
        return max(i.created_at for i in self.inspections)


class Inspection(Versioned, Base):
    __tablename__ = "inspections"

    id = Column(String, primary_key=True, default=_uuid)
    hive_id = Column(String, ForeignKey("hives.id"), nullable=False, index=True)
    date = Column(Date, nullable=False)
    queen_seen = Column(Boolean, nullable=True)
    queen_color = Column(
        SAEnum("white", "yellow", "red", "green", "blue", name="queen_color_enum"),
        nullable=True
    )
    brood_frames = Column(Integer, nullable=True)
    honey_frames = Column(Integer, nullable=True)
    mood = Column(SAEnum("calm", "nervous", "aggressive", name="mood_enum"), nullable=True)
    population_strength = Column(Integer, nullable=True)
    varroa_count = Column(Integer, nullable=True)   # legacy mite count, kept for history
    varroa_level = Column(Integer, nullable=True)   # 0 none, 1 low, 2 medium, 3 high
    swarm_cells_seen = Column(Boolean, nullable=True)
    treatment_applied = Column(String, nullable=True)
    feeding_done = Column(Boolean, nullable=True)
    feeding_type = Column(String, nullable=True)
    weight_kg = Column(Float, nullable=True)
    notes = Column(Text, nullable=True)
    custom_fields = Column(JSON, default=dict)
    # Set by apps that record offline: the same value is reused for every retry, so a
    # second POST returns the stored inspection instead of creating a duplicate.
    client_id = Column(String(64), nullable=True, index=True)
    # Who recorded it, so two people on one hive can see who did what. Empty for records that
    # predate sharing, and when the author's account is gone.
    created_by_id = Column(String, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    created_at = Column(DateTime, default=now_utc)

    hive = relationship("Hive", back_populates="inspections")
    created_by = relationship("User", foreign_keys=[created_by_id])

    @property
    def created_by_name(self):
        return self.created_by.name if self.created_by else None

    __table_args__ = (
        UniqueConstraint("hive_id", "client_id", name="uq_inspection_hive_client_id"),
    )


class HiveMove(Base):
    """One hive taken from one apiary to another, for a reason: the forage it was taken to.

    The names and coordinates of both ends are copied here when the move is made, so the history
    stays true when an apiary is renamed, shifted or deleted afterwards.
    """
    __tablename__ = "hive_moves"

    id = Column(String, primary_key=True, default=_uuid)
    hive_id = Column(String, ForeignKey("hives.id", ondelete="CASCADE"), nullable=False, index=True)
    from_apiary_id = Column(String, ForeignKey("apiaries.id", ondelete="SET NULL"), nullable=True)
    to_apiary_id = Column(String, ForeignKey("apiaries.id", ondelete="SET NULL"), nullable=True)
    moved_on = Column(Date, nullable=False, index=True)
    #: The id the client gave this move, shared by its hives: a repeat finds it again.
    request_id = Column(String, nullable=True, index=True)
    forage = Column(String(100), nullable=True)
    note = Column(Text, nullable=True)
    from_name = Column(String, nullable=False)
    from_latitude = Column(Float, nullable=True)
    from_longitude = Column(Float, nullable=True)
    to_name = Column(String, nullable=False)
    to_latitude = Column(Float, nullable=True)
    to_longitude = Column(Float, nullable=True)
    created_by_id = Column(String, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    created_at = Column(DateTime, default=now_utc)

    hive = relationship("Hive", back_populates="moves")
    created_by = relationship("User", foreign_keys=[created_by_id])


class PlannedTreatment(Versioned, Base):
    """A treatment that is going to happen: which product, for which hive or apiary, by when.

    What has already happened stays the `treatment_applied` text of an inspection; this is the plan,
    and the home summary shows what is due.
    """
    __tablename__ = "planned_treatments"

    id = Column(String, primary_key=True, default=_uuid)
    # Exactly one of the two: one hive, or every hive of an apiary.
    hive_id = Column(String, ForeignKey("hives.id", ondelete="CASCADE"), nullable=True, index=True)
    apiary_id = Column(String, ForeignKey("apiaries.id", ondelete="CASCADE"), nullable=True, index=True)
    product = Column(String(200), nullable=False)
    due_on = Column(Date, nullable=False, index=True)
    note = Column(Text, nullable=True)
    #: The quantity given, as free text. A dose is written the way the product is applied
    #: ("2 x 15 ml per colony", "60 g"), and a number with a unit would lose that (#477).
    amount = Column(String(100), nullable=True)
    #: How long before the honey may be taken. Null where a product has none.
    withdrawal_days = Column(Integer, nullable=True)
    done_on = Column(Date, nullable=True)
    #: How many colonies this covered, **frozen when it was marked done**. Counting them later
    #: would count the colonies that exist later: ten treated in August and three given away in
    #: October would read as seven, in a document an authority may ask to see (#477).
    hive_count_treated = Column(Integer, nullable=True)
    created_by_id = Column(String, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    created_at = Column(DateTime, default=now_utc)

    hive = relationship("Hive", foreign_keys=[hive_id])
    apiary = relationship("Apiary", foreign_keys=[apiary_id])
    created_by = relationship("User", foreign_keys=[created_by_id])

    __table_args__ = (
        CheckConstraint("(apiary_id IS NULL) <> (hive_id IS NULL)", name="ck_treatment_one_target"),
    )


class Share(Base):
    """One beekeeper letting another work on an apiary, or on a single hive.

    The invitation is addressed to an email address. When an account with that address exists
    it is bound to it straight away (`grantee_user_id`); when none does, only the address and
    a token (kept as a hash, the plain value goes into the invitation email) are stored, and
    the invitation is bound to whoever redeems the token.
    """
    __tablename__ = "shares"

    id = Column(String, primary_key=True, default=_uuid)
    owner_id = Column(String, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    grantee_email = Column(String, nullable=False, index=True)  # lower-case
    grantee_user_id = Column(String, ForeignKey("users.id", ondelete="CASCADE"), nullable=True, index=True)
    # Exactly one of the two: a whole apiary, or one hive.
    apiary_id = Column(String, ForeignKey("apiaries.id", ondelete="CASCADE"), nullable=True, index=True)
    hive_id = Column(String, ForeignKey("hives.id", ondelete="CASCADE"), nullable=True, index=True)
    status = Column(String, nullable=False, default="pending")  # pending | accepted
    token_hash = Column(String, unique=True, nullable=True, index=True)
    created_at = Column(DateTime, default=now_utc)
    accepted_at = Column(DateTime, nullable=True)

    owner = relationship("User", foreign_keys=[owner_id])
    grantee = relationship("User", foreign_keys=[grantee_user_id])
    apiary = relationship("Apiary", foreign_keys=[apiary_id])
    hive = relationship("Hive", foreign_keys=[hive_id])

    __table_args__ = (
        CheckConstraint("(apiary_id IS NULL) <> (hive_id IS NULL)", name="ck_share_one_target"),
    )


# ---------------------------------------------------------------------------
# Hornet Tracker (public, no auth)
# ---------------------------------------------------------------------------

class HornetCatch(Base):
    __tablename__ = "hornet_catches"

    id = Column(String, primary_key=True, default=_uuid)
    latitude = Column(Float, nullable=True)
    longitude = Column(Float, nullable=True)
    count = Column(Integer, default=1, nullable=False)
    reporter_name = Column(String, nullable=True)
    created_at = Column(DateTime, default=now_utc)


class HornetNest(Base):
    __tablename__ = "hornet_nests"

    id = Column(String, primary_key=True, default=_uuid)
    latitude = Column(Float, nullable=False)
    longitude = Column(Float, nullable=False)
    status = Column(
        SAEnum("found", "destruction_ordered", "destroyed", name="nest_status_enum"),
        default="found",
        nullable=False,
    )
    reporter_name = Column(String, nullable=True)
    notes = Column(Text, nullable=True)
    photo_url = Column(String, nullable=True)
    created_at = Column(DateTime, default=now_utc)
    updated_at = Column(DateTime, default=now_utc, onupdate=now_utc)


class HornetSighting(Base):
    __tablename__ = "hornet_sightings"

    id = Column(String, primary_key=True, default=_uuid)
    photo_url = Column(String, nullable=False)
    description = Column(Text, nullable=True)
    reporter_name = Column(String, nullable=True)
    latitude = Column(Float, nullable=True)
    longitude = Column(Float, nullable=True)
    status = Column(
        SAEnum("pending", "confirmed", "rejected", name="sighting_status_enum"),
        default="pending",
        nullable=False,
    )
    yes_votes = Column(Integer, default=0, nullable=False)
    no_votes = Column(Integer, default=0, nullable=False)
    # Reports of the photo as objectionable (not "this is no hornet": that is a vote). The third
    # report hides the sighting until an admin decides; see POST /hornets/sightings/{id}/report.
    report_count = Column(Integer, default=0, nullable=False, server_default="0")
    hidden = Column(Boolean, default=False, nullable=False, server_default=false())
    created_at = Column(DateTime, default=now_utc)


# ---------------------------------------------------------------------------
# Hornet Traps (issue #134 — named traps with GPS + daily catch logging)
# ---------------------------------------------------------------------------

import secrets as _secrets


def _trap_code():
    """Generate a random 8-character uppercase alphanumeric access code."""
    return _secrets.token_urlsafe(6)[:8].upper()


class HornetTrap(Base):
    __tablename__ = "hornet_traps"

    id = Column(String, primary_key=True, default=_uuid)
    access_code = Column(String(8), unique=True, nullable=False, index=True, default=_trap_code)
    name = Column(String(200), nullable=False)
    latitude = Column(Float, nullable=False)
    longitude = Column(Float, nullable=False)
    notes = Column(Text, nullable=True)
    owner_name = Column(String(100), nullable=True)
    # Optional: link to a registered user (nullable — anonymous traps allowed)
    user_id = Column(String, ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)
    created_at = Column(DateTime, default=now_utc)

    catches = relationship("HornetTrapCatch", back_populates="trap", cascade="all, delete-orphan")
    owner = relationship("User")


class HornetTrapCatch(Base):
    __tablename__ = "hornet_trap_catches"

    id = Column(String, primary_key=True, default=_uuid)
    trap_id = Column(String, ForeignKey("hornet_traps.id", ondelete="CASCADE"), nullable=False, index=True)
    count = Column(Integer, nullable=False, default=1)
    caught_on = Column(Date, nullable=False)
    created_at = Column(DateTime, default=now_utc)

    trap = relationship("HornetTrap", back_populates="catches")


# ---------------------------------------------------------------------------
# Beekeeping year: what beekeepers say about the dates, and what admins approve
# ---------------------------------------------------------------------------


class YearRating(Base):
    """One beekeeper's verdict on one timeline entry, submitted without an account.

    Deliberately thin: the country and a position rounded to one decimal place (about 11 km —
    enough to group a region, too coarse to point at an apiary). The postal code is looked up
    once and dropped, so nothing here says where somebody keeps bees.

    `device_hash` is a hash of a string the client keeps. It is not an identity, it is what makes
    a second submission from the same browser replace the first instead of counting twice, hence
    the unique constraint with the entry key.
    """

    __tablename__ = "year_ratings"
    __table_args__ = (
        UniqueConstraint("device_hash", "entry_key", name="uq_year_rating_device_entry"),
    )

    id = Column(String, primary_key=True, default=_uuid)
    entry_key = Column(String(80), nullable=False, index=True)
    verdict = Column(
        SAEnum("fits", "too_early", "too_late", "wrong", name="year_verdict_enum"), nullable=False
    )
    # Only meaningful with too_early / too_late: the correction the beekeeper proposes.
    shift_days = Column(Integer, nullable=True)
    # Free text, admins only. Never shown to another user.
    note = Column(Text, nullable=True)
    country = Column(String(2), nullable=False)
    latitude = Column(Float, nullable=False)
    longitude = Column(Float, nullable=False)
    years_keeping = Column(Integer, nullable=True)
    device_hash = Column(String(64), nullable=False, index=True)
    created_at = Column(DateTime, default=now_utc)


class YearProposal(Base):
    """A correction the ratings suggest for one entry in one region, waiting for an admin.

    Nothing a beekeeper submits reaches a calendar on its own. A group of ratings close together
    becomes a row here; only `approved` changes what anybody sees. `rejected` rows are kept on
    purpose, so a recompute does not offer the same group again.
    """

    __tablename__ = "year_proposals"
    __table_args__ = (
        UniqueConstraint("entry_key", "latitude", "longitude", "kind", name="uq_year_proposal_group"),
    )

    id = Column(String, primary_key=True, default=_uuid)
    entry_key = Column(String(80), nullable=False, index=True)
    # "shift" moves the entry; "hide" means it does not apply in that region at all.
    kind = Column(SAEnum("shift", "hide", name="year_proposal_kind_enum"), nullable=False)
    shift_days = Column(Integer, nullable=True)
    rating_count = Column(Integer, nullable=False, default=0)
    latitude = Column(Float, nullable=False)
    longitude = Column(Float, nullable=False)
    radius_km = Column(Integer, nullable=False, default=150)
    country = Column(String(2), nullable=True)
    status = Column(
        SAEnum("pending", "approved", "rejected", name="year_proposal_status_enum"),
        nullable=False,
        default="pending",
        index=True,
    )
    created_at = Column(DateTime, default=now_utc)
    decided_at = Column(DateTime, nullable=True)
    decided_by = Column(String, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)


class Subscription(Base):
    """Where a supporter's access comes from.

    `User.is_supporter` keeps its place and its meaning for all three clients; this table is where
    it now gets its value. The column stays a cache rather than being replaced by a join, because
    every client already reads it out of the user object and a hive list has no business querying
    subscriptions.

    One row per source. A person who buys on the iPhone and later on the website has two, and the
    derivation in `app.utils.entitlements` takes the most generous of them -- which is the honest
    answer, since they paid twice.
    """

    __tablename__ = "subscriptions"
    __table_args__ = (
        # One purchase, one account. Without this the same receipt could be handed to a second
        # account, which is the oldest trick there is.
        UniqueConstraint("source", "store_txn_id", name="uq_subscription_source_txn"),
    )

    id = Column(String, primary_key=True, default=_uuid)
    user_id = Column(String, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)

    source = Column(
        SAEnum("apple", "google", "web", "manual", name="subscription_source_enum"),
        nullable=False,
    )
    # No "none" here: an account without a subscription has no row. The API adds that value so the
    # three clients decode one shape instead of a sometimes-absent body (api-contract.md).
    status = Column(
        SAEnum("active", "grace", "expired", "refunded", "revoked",
               name="subscription_status_enum"),
        nullable=False,
    )

    product_id = Column(String(120), nullable=True)
    # Null for `manual`, which does not expire.
    current_period_end = Column(DateTime, nullable=True)
    will_renew = Column(Boolean, nullable=False, default=False)

    store_txn_id = Column(String(255), nullable=True)
    # What the provider said, kept so a disputed access can be reconstructed rather than argued
    # about. Never sent to a client.
    raw = Column(Text, nullable=True)
    # The provider's own event time. Webhooks retry and arrive out of order; an event older than
    # what is stored is dropped instead of applied.
    event_at = Column(DateTime, nullable=True)

    created_at = Column(DateTime, default=now_utc)
    updated_at = Column(DateTime, default=now_utc, onupdate=now_utc)

    # The cascade is not decoration. Without it, deleting an account makes SQLAlchemy try
    # `UPDATE subscriptions SET user_id = NULL` before removing the user -- and the column is
    # NOT NULL, so the whole delete fails with an integrity error. A paying account could not
    # be deleted at all, which is a right somebody has and not a feature we grant (#17 phase 5).
    #
    # Deliberately without `passive_deletes=True`. The column does carry ON DELETE CASCADE, but
    # handing the work to the database means SQLite (the test engine) and PostgreSQL (production)
    # behave differently unless foreign keys are switched on in SQLite -- and a delete that is
    # proven in tests and not in production is worse than no proof. The ORM deletes the rows
    # itself, identically everywhere, and there are never many of them.
    user = relationship(
        "User",
        backref=backref("subscriptions", cascade="all, delete-orphan"),
    )


# ---------------------------------------------------------------------------
# Invoicing (French invoices and credit notes as Factur-X PDFs)
#
# Behind `settings.invoices_enabled`. Every row belongs to one user and every query filters on
# it; the tests ask each endpoint with a second account to prove it.
#
# Money is stored as decimal text, exactly like the standalone tool it came from: a float would
# turn 7.11 into 7.1100000000000003 and a rounded total would no longer add up. Prices keep up to
# four decimals, line totals two (see `app.invoicing.calc`).
# ---------------------------------------------------------------------------

class InvoiceCompany(Base):
    """The seller's details. A new invoice takes a **copy** of this row, so changing it never
    rewrites an invoice that was already issued."""

    __tablename__ = "invoice_companies"

    user_id = Column(String, ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)
    name = Column(String(200), nullable=True)
    legal_form = Column(String(100), nullable=True)
    capital = Column(String(50), nullable=True)
    address = Column(String(300), nullable=True)
    zip = Column(String(20), nullable=True)
    city = Column(String(100), nullable=True)
    country = Column(String(100), nullable=True, default="France")
    siret = Column(String(20), nullable=True)
    tva_number = Column(String(30), nullable=True)
    rcs = Column(String(100), nullable=True)
    email = Column(String(200), nullable=True)
    phone = Column(String(50), nullable=True)
    iban = Column(String(40), nullable=True)
    bic = Column(String(20), nullable=True)
    # Franchise en base de TVA: no VAT is charged and every rate is 0.
    tva_exempt = Column(Boolean, default=False, nullable=False)
    payment_days = Column(Integer, default=30, nullable=False)
    late_rate = Column(String(200), nullable=True, default="3 x le taux d'intérêt légal")
    prefix = Column(String(10), nullable=False, default="FA")
    # "yearly" | "continuous"; see `calc.invoice_number`.
    number_reset = Column(String(10), nullable=False, default="yearly", server_default="yearly")
    number_digits = Column(Integer, nullable=False, default=4, server_default="4")
    number_start = Column(Integer, nullable=False, default=1, server_default="1")
    footer = Column(Text, nullable=True)
    color = Column(String(7), nullable=True)
    accent = Column(String(7), nullable=True)
    # Name of the current logo in `invoice_logos` (a hash of its content).
    logo = Column(String(60), nullable=True)


class InvoiceLogo(Base):
    """A resized PNG, a few kilobytes, named by a hash of its content. An invoice remembers the
    name in its seller copy, so changing the logo later does not change how an old invoice looks
    when its PDF is made again."""

    __tablename__ = "invoice_logos"

    user_id = Column(String, ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)
    name = Column(String(60), primary_key=True)
    data = Column(LargeBinary, nullable=False)


class InvoiceCustomer(Base):
    __tablename__ = "invoice_customers"

    id = Column(String, primary_key=True, default=_uuid)
    user_id = Column(String, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    name = Column(String(200), nullable=False)
    address = Column(String(300), nullable=True)
    zip = Column(String(20), nullable=True)
    city = Column(String(100), nullable=True)
    country = Column(String(100), nullable=True, default="France")
    siret = Column(String(20), nullable=True)
    tva_number = Column(String(30), nullable=True)
    email = Column(String(200), nullable=True)
    is_business = Column(Boolean, default=False, nullable=False)


class InvoiceProduct(Base):
    __tablename__ = "invoice_products"

    id = Column(String, primary_key=True, default=_uuid)
    user_id = Column(String, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    name = Column(String(200), nullable=False)
    description = Column(String(500), nullable=True)
    unit = Column(String(30), nullable=False, default="pièce")
    price_ht = Column(String(20), nullable=False)   # decimal text, up to 4 places
    vat_rate = Column(String(6), nullable=False, default="5.5")


class Invoice(Base):
    """An invoice or a credit note. **Never updated, never deleted** (except with the account):
    a mistake is corrected by a credit note, which is the rule for invoices in France."""

    __tablename__ = "invoices"
    __table_args__ = (
        # One number sequence per user and year, shared by invoices and credit notes. The database
        # enforces it, so two requests at the same moment cannot both take the same number.
        UniqueConstraint("user_id", "year", "seq", name="uq_invoice_user_year_seq"),
    )

    id = Column(String, primary_key=True, default=_uuid)
    user_id = Column(String, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    year = Column(Integer, nullable=False)
    seq = Column(Integer, nullable=False)
    number = Column(String(40), nullable=False)
    kind = Column(String(10), nullable=False, default="invoice")   # "invoice" | "credit"
    issue_date = Column(String(10), nullable=False)                  # YYYY-MM-DD
    delivery_date = Column(String(10), nullable=True)
    due_date = Column(String(10), nullable=True)
    operation = Column(String(100), nullable=True)
    payment_method = Column(String(60), nullable=True)
    notes = Column(Text, nullable=True)
    # The seller and the customer as they were on the day, and the lines. Copies, not links.
    seller = Column(JSON, nullable=False)
    customer = Column(JSON, nullable=False)
    lines = Column(JSON, nullable=False)
    total_ht = Column(String(20), nullable=False)
    total_tva = Column(String(20), nullable=False)
    total_ttc = Column(String(20), nullable=False)
    # Only for a credit note: what it corrects.
    ref_id = Column(String, ForeignKey("invoices.id", ondelete="CASCADE"), nullable=True, index=True)
    ref_number = Column(String(40), nullable=True)
    ref_date = Column(String(10), nullable=True)
    reason = Column(Text, nullable=True)
    created_at = Column(DateTime, default=now_utc, nullable=False)


class NewsEntry(Base):
    """One entry of the public news page, written in the admin editor (#614).

    Entries published before the editor existed stay in `lib/news.ts` in the website;
    the page shows both.
    """

    __tablename__ = "news_entries"

    id = Column(String, primary_key=True, default=_uuid)
    date = Column(Date, nullable=False)
    tag = Column(String(10), nullable=False)
    # {"en": {"title": ..., "body": ...}, ...} for all five locales; a draft may leave some empty.
    text = Column(JSON, nullable=False)
    published = Column(Boolean, nullable=False, default=False, index=True)
    # An important entry is also shown once as a dismissible banner in the apps (#736).
    important = Column(Boolean, nullable=False, default=False, server_default="0")
    created_at = Column(DateTime, default=now_utc, nullable=False)
    updated_at = Column(DateTime, default=now_utc, onupdate=now_utc, nullable=False)
