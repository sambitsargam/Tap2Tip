"""Initial database schema

Revision ID: 001
Revises: 
Create Date: 2025-08-04 12:00:00.000000

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision = '001'
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Create creators table
    op.create_table('creators',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('telegram_id', sa.BigInteger(), nullable=False),
        sa.Column('username', sa.String(length=255), nullable=True),
        sa.Column('hathor_address', sa.String(length=255), nullable=False),
        sa.Column('total_received', sa.Numeric(precision=18, scale=8), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=True),
        sa.Column('updated_at', sa.DateTime(), nullable=True),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_creators_telegram_id'), 'creators', ['telegram_id'], unique=False)
    op.create_unique_constraint(None, 'creators', ['telegram_id'])
    
    # Create supporters table
    op.create_table('supporters',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('telegram_id', sa.BigInteger(), nullable=False),
        sa.Column('username', sa.String(length=255), nullable=True),
        sa.Column('total_tipped', sa.Numeric(precision=18, scale=8), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=True),
        sa.Column('updated_at', sa.DateTime(), nullable=True),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_supporters_telegram_id'), 'supporters', ['telegram_id'], unique=False)
    op.create_unique_constraint(None, 'supporters', ['telegram_id'])
    
    # Create tip_queue table
    op.create_table('tip_queue',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('supporter_id', sa.Integer(), nullable=False),
        sa.Column('creator_id', sa.Integer(), nullable=False),
        sa.Column('amount', sa.Numeric(precision=18, scale=8), nullable=False),
        sa.Column('status', sa.String(length=50), nullable=True),
        sa.Column('tx_hash', sa.String(length=255), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=True),
        sa.Column('processed_at', sa.DateTime(), nullable=True),
        sa.ForeignKeyConstraint(['creator_id'], ['creators.id'], ),
        sa.ForeignKeyConstraint(['supporter_id'], ['supporters.id'], ),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_tip_queue_status'), 'tip_queue', ['status'], unique=False)
    
    # Create tip_records table
    op.create_table('tip_records',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('supporter_id', sa.Integer(), nullable=False),
        sa.Column('creator_id', sa.Integer(), nullable=False),
        sa.Column('amount', sa.Numeric(precision=18, scale=8), nullable=False),
        sa.Column('tx_hash', sa.String(length=255), nullable=False),
        sa.Column('block_height', sa.Integer(), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=True),
        sa.Column('confirmed_at', sa.DateTime(), nullable=True),
        sa.ForeignKeyConstraint(['creator_id'], ['creators.id'], ),
        sa.ForeignKeyConstraint(['supporter_id'], ['supporters.id'], ),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_tip_records_tx_hash'), 'tip_records', ['tx_hash'], unique=False)


def downgrade() -> None:
    op.drop_index(op.f('ix_tip_records_tx_hash'), table_name='tip_records')
    op.drop_table('tip_records')
    op.drop_index(op.f('ix_tip_queue_status'), table_name='tip_queue')
    op.drop_table('tip_queue')
    op.drop_constraint(None, 'supporters', type_='unique')
    op.drop_index(op.f('ix_supporters_telegram_id'), table_name='supporters')
    op.drop_table('supporters')
    op.drop_constraint(None, 'creators', type_='unique')
    op.drop_index(op.f('ix_creators_telegram_id'), table_name='creators')
    op.drop_table('creators')
