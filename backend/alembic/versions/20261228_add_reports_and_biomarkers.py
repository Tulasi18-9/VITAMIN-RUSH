"""add reports and biomarkers

Revision ID: 0004
Revises: 0003
"""

import sqlalchemy as sa
from alembic import op

revision = '0004'
down_revision = '0003'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table('reports',
    sa.Column('id', sa.Uuid(), nullable=False),
    sa.Column('user_id', sa.Uuid(), nullable=False),
    sa.Column('collected_on', sa.Date(), nullable=True),
    sa.Column('read_by', sa.String(length=10), nullable=False),
    sa.Column('checked', sa.Boolean(), server_default=sa.text('false'), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint("read_by IN ('text', 'ocr')", name=op.f('ck_reports_read_by_known')),
    sa.ForeignKeyConstraint(['user_id'], ['users.id'], name=op.f('fk_reports_user_id_users'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_reports'))
    )
    op.create_index(op.f('ix_reports_user_id'), 'reports', ['user_id'], unique=False)
    op.create_table('biomarkers',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('report_id', sa.Uuid(), nullable=False),
    sa.Column('test', sa.String(length=30), nullable=False),
    sa.Column('value', sa.Double(), nullable=True),
    sa.Column('unit', sa.String(length=10), nullable=True),
    sa.Column('ref_low', sa.Double(), nullable=True),
    sa.Column('ref_high', sa.Double(), nullable=True),
    sa.Column('source_line', sa.Text(), nullable=True),
    sa.Column('unclear', sa.Boolean(), server_default=sa.text('false'), nullable=False),
    sa.CheckConstraint('ref_low <= ref_high', name=op.f('ck_biomarkers_range_ordered')),
    sa.CheckConstraint('value >= 0', name=op.f('ck_biomarkers_value_not_negative')),
    sa.ForeignKeyConstraint(['report_id'], ['reports.id'], name=op.f('fk_biomarkers_report_id_reports'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_biomarkers')),
    sa.UniqueConstraint('report_id', 'test', name=op.f('uq_biomarkers_report_id_test'))
    )


def downgrade() -> None:
    op.drop_table('biomarkers')
    op.drop_index(op.f('ix_reports_user_id'), table_name='reports')
    op.drop_table('reports')
