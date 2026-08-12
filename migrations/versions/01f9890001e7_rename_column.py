"""rename column

Revision ID: 01f9890001e7
Revises: 753bae7e5dea
Create Date: 2026-08-11 23:50:13.700209

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '01f9890001e7'
down_revision = '753bae7e5dea'
branch_labels = None
depends_on = None


def upgrade():
    with op.batch_alter_table('user', schema=None) as batch_op:
        batch_op.alter_column('id', new_column_name='user_id')


def downgrade():
    with op.batch_alter_table('user', schema=None) as batch_op:
        batch_op.alter_column('user_id', new_column_name='id')
