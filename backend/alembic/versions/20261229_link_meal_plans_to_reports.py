"""link meal plans to reports

Revision ID: 0008
Revises: 0007
"""

import sqlalchemy as sa
from alembic import op

revision = '0008'
down_revision = '0007'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column('meal_plans', sa.Column('report_id', sa.Uuid(), nullable=True))
    op.create_foreign_key(op.f('fk_meal_plans_report_id_reports'), 'meal_plans', 'reports', ['report_id'], ['id'], ondelete='SET NULL')
    op.create_index(op.f('ix_meal_plans_report_id'), 'meal_plans', ['report_id'])


def downgrade() -> None:
    op.drop_index(op.f('ix_meal_plans_report_id'), table_name='meal_plans')
    op.drop_constraint(op.f('fk_meal_plans_report_id_reports'), 'meal_plans', type_='foreignkey')
    op.drop_column('meal_plans', 'report_id')
