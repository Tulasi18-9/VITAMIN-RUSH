"""add foods and nutrients

Revision ID: 0003
Revises: 0002
"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql
revision = '0003'
down_revision = '0002'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table('food_items',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('source', sa.String(length=20), nullable=False),
    sa.Column('source_id', sa.String(length=20), nullable=False),
    sa.Column('name', sa.String(length=200), nullable=False),
    sa.Column('description', sa.Text(), nullable=False),
    sa.Column('aliases', postgresql.ARRAY(sa.Text()), server_default=sa.text("'{}'"), nullable=False),
    sa.Column('category', sa.String(length=20), nullable=False),
    sa.Column('diet', sa.String(length=20), nullable=True),
    sa.Column('allergens', postgresql.ARRAY(sa.Text()), server_default=sa.text("'{}'"), nullable=False),
    sa.Column('conflicts', postgresql.ARRAY(sa.Text()), server_default=sa.text("'{}'"), nullable=False),
    sa.Column('ingredients', postgresql.ARRAY(sa.Text()), server_default=sa.text("'{}'"), nullable=False),
    sa.Column('fortified', postgresql.ARRAY(sa.Text()), server_default=sa.text("'{}'"), nullable=False),
    sa.Column('cost_level', sa.Integer(), nullable=True),
    sa.Column('serving_grams', sa.Double(), nullable=False),
    sa.Column('serving_label', sa.String(length=80), nullable=False),
    sa.Column('image_url', sa.Text(), nullable=True),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint("diet IN ('vegan', 'vegetarian', 'eggetarian', 'non_vegetarian')", name=op.f('ck_food_items_diet_known')),
    sa.CheckConstraint("source IN ('usda_survey', 'usda_sr', 'open_food_facts')", name=op.f('ck_food_items_source_known')),
    sa.CheckConstraint('cost_level BETWEEN 1 AND 3', name=op.f('ck_food_items_cost_range')),
    sa.CheckConstraint('serving_grams > 0', name=op.f('ck_food_items_serving_positive')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_food_items')),
    sa.UniqueConstraint('source', 'source_id', name=op.f('uq_food_items_source_source_id'))
    )
    op.create_index('ix_food_items_category', 'food_items', ['category'], unique=False)
    op.create_table('food_nutrients',
    sa.Column('food_id', sa.Integer(), nullable=False),
    sa.Column('nutrient', sa.String(length=20), nullable=False),
    sa.Column('amount', sa.Double(), nullable=False),
    sa.CheckConstraint('amount >= 0', name=op.f('ck_food_nutrients_amount_not_negative')),
    sa.ForeignKeyConstraint(['food_id'], ['food_items.id'], name=op.f('fk_food_nutrients_food_id_food_items'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('food_id', 'nutrient', name=op.f('pk_food_nutrients'))
    )


def downgrade() -> None:
    op.drop_table('food_nutrients')
    op.drop_index('ix_food_items_category', table_name='food_items')
    op.drop_table('food_items')
