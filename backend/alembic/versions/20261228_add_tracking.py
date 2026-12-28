"""add tracking

Revision ID: 0006
Revises: 0005
"""

import sqlalchemy as sa
from alembic import op

revision = '0006'
down_revision = '0005'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table('habit_logs',
    sa.Column('user_id', sa.Uuid(), nullable=False),
    sa.Column('log_date', sa.Date(), nullable=False),
    sa.Column('habit', sa.String(length=30), nullable=False),
    sa.ForeignKeyConstraint(['user_id'], ['users.id'], name=op.f('fk_habit_logs_user_id_users'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('user_id', 'log_date', 'habit', name=op.f('pk_habit_logs'))
    )
    op.create_table('meal_logs',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('user_id', sa.Uuid(), nullable=False),
    sa.Column('log_date', sa.Date(), nullable=False),
    sa.Column('slot', sa.String(length=10), nullable=False),
    sa.Column('food_id', sa.Integer(), nullable=False),
    sa.Column('grams', sa.Double(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint("slot IN ('breakfast', 'lunch', 'snack', 'dinner')", name=op.f('ck_meal_logs_slot_known')),
    sa.CheckConstraint('grams > 0', name=op.f('ck_meal_logs_grams_positive')),
    sa.ForeignKeyConstraint(['food_id'], ['food_items.id'], name=op.f('fk_meal_logs_food_id_food_items'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['user_id'], ['users.id'], name=op.f('fk_meal_logs_user_id_users'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_meal_logs'))
    )
    op.create_index('ix_meal_logs_user_id_log_date', 'meal_logs', ['user_id', 'log_date'], unique=False)
    op.create_table('water_logs',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('user_id', sa.Uuid(), nullable=False),
    sa.Column('log_date', sa.Date(), nullable=False),
    sa.Column('ml', sa.Integer(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint('ml > 0', name=op.f('ck_water_logs_ml_positive')),
    sa.ForeignKeyConstraint(['user_id'], ['users.id'], name=op.f('fk_water_logs_user_id_users'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_water_logs'))
    )
    op.create_index('ix_water_logs_user_id_log_date', 'water_logs', ['user_id', 'log_date'], unique=False)
    op.add_column('health_profiles', sa.Column('water_goal_ml', sa.Integer(), nullable=True))
    op.create_check_constraint(op.f('ck_health_profiles_water_goal_range'), 'health_profiles', 'water_goal_ml BETWEEN 500 AND 5000')


def downgrade() -> None:
    op.drop_column('health_profiles', 'water_goal_ml')
    op.drop_index('ix_water_logs_user_id_log_date', table_name='water_logs')
    op.drop_table('water_logs')
    op.drop_index('ix_meal_logs_user_id_log_date', table_name='meal_logs')
    op.drop_table('meal_logs')
    op.drop_table('habit_logs')
