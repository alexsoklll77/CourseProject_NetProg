"""Initial catalog and users schema."""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import JSONB

revision = '0001'
down_revision = None
branch_labels = None
depends_on = None


def upgrade():
    op.create_table('users', sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('username', sa.String(100), nullable=False, unique=True),
        sa.Column('password_hash', sa.Text(), nullable=False))
    op.create_table('items', sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('sku', sa.String(100), nullable=False, unique=True),
        sa.Column('slug', sa.String(200), nullable=False, unique=True),
        sa.Column('name', sa.String(250), nullable=False),
        sa.Column('brand', sa.String(100), nullable=False),
        sa.Column('category', sa.String(100), nullable=False),
        sa.Column('description', sa.Text(), nullable=False),
        sa.Column('specifications', sa.JSON().with_variant(JSONB(), 'postgresql'), nullable=False),
        sa.Column('source_url', sa.Text()), sa.Column('source_currency', sa.String(3)),
        *[sa.Column(key, sa.Numeric(14, 2)) for key in ('source_sale_price', 'source_list_price', 'price_uah')],
        sa.Column('stock', sa.Integer()), sa.Column('image', sa.Text()), sa.Column('source_image_url', sa.Text()),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        *[sa.CheckConstraint(f'{key} >= 0', name=f'ck_items_{key}') for key in ('price_uah', 'source_sale_price', 'source_list_price', 'stock')])
    op.create_index('ix_items_category', 'items', ['category'])


def downgrade():
    op.drop_table('items')
    op.drop_table('users')
