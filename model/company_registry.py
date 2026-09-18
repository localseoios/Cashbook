import logging
import sqlite3
import os
from datetime import datetime
from model.base_model import BaseModel
from utils.db_utils import get_db_connection

logger = logging.getLogger(__name__)


class CompanyRegistry(BaseModel):
    """Model for managing company registry in admin database"""

    def __init__(self, db_path):
        """Initialize the CompanyRegistry model with database path"""
        super().__init__(db_path)
        self._table_name = "companies"

    def table_name(self):
        """Return the table name for this model"""
        return self._table_name

    def fields(self):
        """Return a list of field names for this model"""
        return [
            'id', 'name', 'db_filename', 'address', 'phone', 'email', 
            'trd_no', 'description', 'category_id', 'currency_code',
            'created_at', 'updated_at'
        ]

    def primary_key(self):
        """Return the primary key field name"""
        return "id"

    def register_company(self, name, db_filename, address=None, phone=None, email=None,
                        trd_no=None, description=None, category_id=None, currency_code='USD'):
        """Register a new company in the admin database"""
        try:
            with get_db_connection(self.db_path) as (conn, cursor):
                # Enable foreign keys

                # Insert the company
                cursor.execute('''
                    INSERT INTO companies (
                        name, db_filename, address, phone, email, trd_no,
                        description, category_id, currency_code, created_at, updated_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)
                ''', (name, db_filename, address, phone, email, trd_no, description, category_id, currency_code))

                company_id = cursor.lastrowid
                conn.commit()
                return company_id

        except sqlite3.IntegrityError as e:
            if "UNIQUE constraint failed" in str(e):
                raise ValueError(f"Company '{name}' already exists")
            else:
                raise
        except sqlite3.Error as e:
            logger.error(f"Database error: {e}")
            raise

    def update_company(self, company_id, name=None, address=None, phone=None, email=None,
                      trd_no=None, description=None, category_id=None, currency_code=None,
                      db_filename=None):
        """Update an existing company"""
        try:
            with get_db_connection(self.db_path) as (conn, cursor):
                # Enable foreign keys

                # Build update query dynamically
                updates = []
                params = []

                if name is not None:
                    updates.append("name = ?")
                    params.append(name)
                if db_filename is not None:
                    updates.append("db_filename = ?")
                    params.append(db_filename)
                if address is not None:
                    updates.append("address = ?")
                    params.append(address)
                if phone is not None:
                    updates.append("phone = ?")
                    params.append(phone)
                if email is not None:
                    updates.append("email = ?")
                    params.append(email)
                if trd_no is not None:
                    updates.append("trd_no = ?")
                    params.append(trd_no)
                if description is not None:
                    updates.append("description = ?")
                    params.append(description)
                if category_id is not None:
                    updates.append("category_id = ?")
                    params.append(category_id)
                if currency_code is not None:
                    updates.append("currency_code = ?")
                    params.append(currency_code)

                if updates:
                    updates.append("updated_at = CURRENT_TIMESTAMP")
                    params.append(company_id)

                    query = f"UPDATE companies SET {', '.join(updates)} WHERE id = ?"
                    cursor.execute(query, params)

                    if cursor.rowcount == 0:
                        raise ValueError(f"Company with ID {company_id} not found")

                    conn.commit()
                    return True

        except sqlite3.IntegrityError as e:
            if "UNIQUE constraint failed" in str(e):
                raise ValueError(f"Company '{name}' already exists")
            else:
                raise
        except sqlite3.Error as e:
            logger.error(f"Database error: {e}")
            raise

    def delete_company(self, company_id):
        """Delete a company from registry (does not delete the database file)"""
        try:
            with get_db_connection(self.db_path) as (conn, cursor):
                # Get company info before deletion
                cursor.execute("SELECT name, db_filename FROM companies WHERE id = ?", (company_id,))
                company_info = cursor.fetchone()

                if not company_info:
                    raise ValueError(f"Company with ID {company_id} not found")

                # Delete the company
                cursor.execute("DELETE FROM companies WHERE id = ?", (company_id,))
                conn.commit()

                return company_info

        except sqlite3.Error as e:
            logger.error(f"Database error: {e}")
            raise

    def get_all_companies(self):
        """Get all companies with their category information"""
        try:
            with get_db_connection(self.db_path) as (conn, cursor):
                cursor.execute('''
                    SELECT c.id, c.name, c.db_filename, c.address, c.phone, c.email,
                           c.trd_no, c.description, c.category_id, c.currency_code,
                           c.created_at, c.updated_at,
                           cat.name as category_name, cat.color as category_color
                    FROM companies c
                    LEFT JOIN company_categories cat ON c.category_id = cat.id
                    ORDER BY c.name
                ''')

                companies = []
                for row in cursor.fetchall():
                    companies.append({
                        'id': row[0],
                        'name': row[1],
                        'db_filename': row[2],
                        'address': row[3],
                        'phone': row[4],
                        'email': row[5],
                        'trd_no': row[6],
                        'description': row[7],
                        'category_id': row[8],
                        'currency_code': row[9],
                        'created_at': row[10],
                        'updated_at': row[11],
                        'category_name': row[12],
                        'category_color': row[13]
                    })

                return companies

        except sqlite3.Error as e:
            logger.error(f"Database error: {e}")
            raise

    def get_company_by_id(self, company_id):
        """Get a specific company by ID"""
        try:
            with get_db_connection(self.db_path) as (conn, cursor):
                cursor.execute('''
                    SELECT c.id, c.name, c.db_filename, c.address, c.phone, c.email,
                           c.trd_no, c.description, c.category_id, c.currency_code,
                           c.created_at, c.updated_at,
                           cat.name as category_name, cat.color as category_color
                    FROM companies c
                    LEFT JOIN company_categories cat ON c.category_id = cat.id
                    WHERE c.id = ?
                ''', (company_id,))

                row = cursor.fetchone()
                if row:
                    return {
                        'id': row[0],
                        'name': row[1],
                        'db_filename': row[2],
                        'address': row[3],
                        'phone': row[4],
                        'email': row[5],
                        'trd_no': row[6],
                        'description': row[7],
                        'category_id': row[8],
                        'currency_code': row[9],
                        'created_at': row[10],
                        'updated_at': row[11],
                        'category_name': row[12],
                        'category_color': row[13]
                    }
                return None

        except sqlite3.Error as e:
            logger.error(f"Database error: {e}")
            raise

    def get_company_by_name(self, name):
        """Get a company by name"""
        try:
            with get_db_connection(self.db_path) as (conn, cursor):
                cursor.execute('''
                    SELECT c.id, c.name, c.db_filename, c.address, c.phone, c.email,
                           c.trd_no, c.description, c.category_id, c.currency_code,
                           c.created_at, c.updated_at,
                           cat.name as category_name, cat.color as category_color
                    FROM companies c
                    LEFT JOIN company_categories cat ON c.category_id = cat.id
                    WHERE c.name = ?
                ''', (name,))

                row = cursor.fetchone()
                if row:
                    return {
                        'id': row[0],
                        'name': row[1],
                        'db_filename': row[2],
                        'address': row[3],
                        'phone': row[4],
                        'email': row[5],
                        'trd_no': row[6],
                        'description': row[7],
                        'category_id': row[8],
                        'currency_code': row[9],
                        'created_at': row[10],
                        'updated_at': row[11],
                        'category_name': row[12],
                        'category_color': row[13]
                    }
                return None

        except sqlite3.Error as e:
            logger.error(f"Database error: {e}")
            raise

    def get_companies_for_user(self, user_id):
        """Get companies assigned to a specific user via user_companies table.

        Returns list of company dicts (same format as get_all_companies)
        filtered to only those the user has access to.
        """
        try:
            with get_db_connection(self.db_path) as (conn, cursor):
                cursor.execute('''
                    SELECT c.id, c.name, c.db_filename, c.address, c.phone, c.email,
                           c.trd_no, c.description, c.category_id, c.currency_code,
                           c.created_at, c.updated_at,
                           cat.name as category_name, cat.color as category_color,
                           uc.permission
                    FROM companies c
                    LEFT JOIN company_categories cat ON c.category_id = cat.id
                    INNER JOIN user_companies uc ON c.id = uc.company_id
                    WHERE uc.user_id = ?
                    ORDER BY c.name
                ''', (user_id,))

                companies = []
                for row in cursor.fetchall():
                    companies.append({
                        'id': row[0],
                        'name': row[1],
                        'db_filename': row[2],
                        'address': row[3],
                        'phone': row[4],
                        'email': row[5],
                        'trd_no': row[6],
                        'description': row[7],
                        'category_id': row[8],
                        'currency_code': row[9],
                        'created_at': row[10],
                        'updated_at': row[11],
                        'category_name': row[12],
                        'category_color': row[13],
                        'permission': row[14],
                    })

                return companies

        except sqlite3.Error as e:
            logger.error(f"Database error: {e}")
            raise

    def get_companies_by_category(self, category_id):
        """Get all companies in a specific category"""
        try:
            with get_db_connection(self.db_path) as (conn, cursor):
                cursor.execute('''
                    SELECT c.id, c.name, c.db_filename, c.address, c.phone, c.email,
                           c.trd_no, c.description, c.category_id, c.currency_code,
                           c.created_at, c.updated_at,
                           cat.name as category_name, cat.color as category_color
                    FROM companies c
                    LEFT JOIN company_categories cat ON c.category_id = cat.id
                    WHERE c.category_id = ?
                    ORDER BY c.name
                ''', (category_id,))

                companies = []
                for row in cursor.fetchall():
                    companies.append({
                        'id': row[0],
                        'name': row[1],
                        'db_filename': row[2],
                        'address': row[3],
                        'phone': row[4],
                        'email': row[5],
                        'trd_no': row[6],
                        'description': row[7],
                        'category_id': row[8],
                        'currency_code': row[9],
                        'created_at': row[10],
                        'updated_at': row[11],
                        'category_name': row[12],
                        'category_color': row[13]
                    })

                return companies

        except sqlite3.Error as e:
            logger.error(f"Database error: {e}")
            raise
