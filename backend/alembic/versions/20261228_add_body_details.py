"""add body details

Revision ID: 0007
Revises: 0006
"""

import sqlalchemy as sa
from alembic import op

revision = '0007'
down_revision = '0006'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column('health_profiles', sa.Column('gender', sa.String(length=10), nullable=True))
    op.add_column('health_profiles', sa.Column('weight_kg', sa.Double(), nullable=True))
    op.add_column('health_profiles', sa.Column('height_cm', sa.Integer(), nullable=True))
    op.create_check_constraint(op.f('ck_health_profiles_gender_known'), 'health_profiles', "gender IN ('female', 'male', 'other')")
    op.create_check_constraint(op.f('ck_health_profiles_weight_range'), 'health_profiles', 'weight_kg BETWEEN 25 AND 300')
    op.create_check_constraint(op.f('ck_health_profiles_height_range'), 'health_profiles', 'height_cm BETWEEN 100 AND 250')


def downgrade() -> None:
    op.drop_column('health_profiles', 'height_cm')
    op.drop_column('health_profiles', 'weight_kg')
    op.drop_column('health_profiles', 'gender')
