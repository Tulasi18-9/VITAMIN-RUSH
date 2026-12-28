"""add profiles and session version

Revision ID: 0002
Revises: 0001
"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql
revision = '0002'
down_revision = '0001'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table('health_profiles',
    sa.Column('user_id', sa.Uuid(), nullable=False),
    sa.Column('age', sa.Integer(), nullable=True),
    sa.Column('diet', sa.String(length=20), nullable=True),
    sa.Column('activity_level', sa.String(length=20), nullable=True),
    sa.Column('weekly_budget_inr', sa.Integer(), nullable=True),
    sa.Column('restrictions', postgresql.ARRAY(sa.String(length=40)), server_default=sa.text("'{}'"), nullable=False),
    sa.Column('goals', postgresql.ARRAY(sa.String(length=40)), server_default=sa.text("'{}'"), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint("activity_level IN ('low', 'light', 'moderate', 'high')", name=op.f('ck_health_profiles_activity_known')),
    sa.CheckConstraint("diet IN ('vegetarian', 'eggetarian', 'vegan', 'non_vegetarian')", name=op.f('ck_health_profiles_diet_known')),
    sa.CheckConstraint('age BETWEEN 13 AND 120', name=op.f('ck_health_profiles_age_range')),
    sa.CheckConstraint('weekly_budget_inr BETWEEN 100 AND 100000', name=op.f('ck_health_profiles_budget_range')),
    sa.ForeignKeyConstraint(['user_id'], ['users.id'], name=op.f('fk_health_profiles_user_id_users'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('user_id', name=op.f('pk_health_profiles'))
    )
    op.create_table('food_allergies',
    sa.Column('user_id', sa.Uuid(), nullable=False),
    sa.Column('name', sa.String(length=40), nullable=False),
    sa.CheckConstraint('name = lower(name)', name=op.f('ck_food_allergies_name_lowercase')),
    sa.ForeignKeyConstraint(['user_id'], ['health_profiles.user_id'], name=op.f('fk_food_allergies_user_id_health_profiles'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('user_id', 'name', name=op.f('pk_food_allergies'))
    )
    op.add_column('users', sa.Column('token_version', sa.Integer(), server_default=sa.text('0'), nullable=False))
    # Accounts made before this migration need an empty profile too.
    op.execute("INSERT INTO health_profiles (user_id) SELECT id FROM users")


def downgrade() -> None:
    op.drop_column('users', 'token_version')
    op.drop_table('food_allergies')
    op.drop_table('health_profiles')
