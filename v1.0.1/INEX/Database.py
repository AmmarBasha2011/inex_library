import re
import sqlite3

_IDENTIFIER = re.compile(r'^[A-Za-z_][A-Za-z0-9_]*$')
_COLUMN_TYPE = re.compile(r'^[A-Za-z0-9_ (),.]+$')


def _identifier(name, what):
    '''Return name if it is a plain SQL identifier, otherwise raise ValueError.'''
    if not isinstance(name, str) or not _IDENTIFIER.match(name):
        raise ValueError(f"Invalid {what}: {name!r}")
    return name


def _column_type(definition):
    '''Return a column definition such as 'TEXT NOT NULL' if it has no quotes, semicolons or comments.'''
    if not isinstance(definition, str) or not _COLUMN_TYPE.match(definition):
        raise ValueError(f"Invalid column type: {definition!r}")
    return definition

class Database:
    '''
    Class for creating and managing SQLite databases.

    Attributes:
    - connection: sqlite3 connection object
    - database_name: name of the database file

    Methods:
    - __init__: Initializes the database with a name and optional password.
    - create_table: Creates a table in the database with the given name and columns.
    - fetch: Fetches data from the database table based on the given conditions.

    Notes:
    - If the password is not provided, the database will not be encrypted.
    - The password should be kept confidential to ensure the security of the database.
    '''
    
    def __init__(self, database_name, password=None):
        '''
        Initializes the database with a name and optional password.

        Args:
        - database_name (str): Name of the database file.
        - password (str): Password for encrypting the database. If not provided, the database will not be encrypted.

        Returns:
        - A Database object.
        '''
        
        try:
            if password:
                self.connection = sqlite3.connect(f'{database_name}?key={password}', uri=True)
            else:
                self.connection = sqlite3.connect(database_name)
            self.connection.row_factory = sqlite3.Row
            self.database_name = database_name
        except sqlite3.Error as e:
            print(f"An error occurred: {e}")
            self.connection = None
    
    def create_table(self, table_name, columns=[{"id": "INTEGER PRIMARY KEY AUTOINCREMENT"}]):
        '''
        Creates a table in the database with the given name and columns.

        Args:
        - table_name (str): Name of the table to create.
        - columns (list): List of dictionaries containing the column names and types. Each dictionary should have the column name as the key and the column type as the value.

        Returns:
        - True if the table was created successfully, False otherwise.

        Notes:
        - The table will be created with the given columns and an "id" column as the primary key with auto increment.
        - The columns should be a list of dictionaries, where each dictionary contains the column name and type.
        '''
        
        try:
            table_name = _identifier(table_name, "table name")
            definitions = ", ".join(
                f"{_identifier(column_name, 'column name')} {_column_type(column_type)}"
                for column_name, column_type in columns.items()
            )
            cursor = self.connection.cursor()
            cursor.execute(f'CREATE TABLE IF NOT EXISTS {table_name} ({definitions})')
            return True
        except sqlite3.Error as e:
            print(f"An error occurred: {e}")
            return False
        
    def fetch(self, table_name, columns=["*"], where=[None], type="all"):
        '''
        Fetches data from the database table based on the given conditions.

        Args:
        - table_name (str): Name of the table to fetch from.
        - columns (list): List of column names to fetch. If not provided, all columns will be fetched.
        - where (list): List of conditions to filter the data. Each condition should be a string with the column name, operator, and value.
        - type (str): Type of fetch to perform. If "one", only one row will be fetched. If "all", all rows will be fetched.

        Returns:
        - If type is "one", a single row as a dictionary. If type is "all", a list of dictionaries containing all the rows.

        Notes:
        - The where parameter should be a list of strings with the column name, operator, and value.
        - The type parameter should be "one" or "all".
        '''
        
        if type not in ("one", "all"):
            print("Invalid type")
            return []

        table_name = _identifier(table_name, "table name")
        column_list = ", ".join("*" if column == "*" else _identifier(column, "column name") for column in columns)
        query = f'SELECT {column_list} FROM {table_name}'
        parameters = ()
        if where and where[0] is not None:
            # where = [condition, value, ...]: the condition uses ? placeholders and the
            # values are bound by sqlite3, as in the README example.
            query += f' WHERE {where[0]}'
            parameters = tuple(where[1:])

        try:
            cursor = self.connection.cursor()
            cursor.execute(query, parameters)
            return cursor.fetchone() if type == "one" else cursor.fetchall()
        except sqlite3.Error as e:
            print(f"An error occurred: {e}")
            return []
