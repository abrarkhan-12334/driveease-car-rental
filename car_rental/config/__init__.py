"""Configure PyMySQL as the MySQLdb driver for Django (with XAMPP MariaDB 10.4 compatibility)."""
import pymysql

# Satisfy Django's mysqlclient version check
pymysql.version_info = (2, 2, 1, "final", 0)
pymysql.install_as_MySQLdb()

# Allow Django 6.x to run smoothly on XAMPP's bundled MariaDB 10.4.x
# (MySQL 8.0+ and MariaDB 10.11+ are unaffected by this compatibility shim.)
from django.db.backends.mysql.base import DatabaseWrapper
from django.db.backends.mysql.features import DatabaseFeatures

_orig_check = DatabaseWrapper.check_database_version_supported


def _compat_check_database_version_supported(self):
    if self.mysql_is_mariadb and self.mysql_version < (10, 11):
        return
    _orig_check(self)


DatabaseWrapper.check_database_version_supported = _compat_check_database_version_supported

# MariaDB < 10.5 does not support INSERT ... RETURNING
DatabaseFeatures.can_return_columns_from_insert = property(
    lambda self: False
    if (self.connection.mysql_is_mariadb and self.connection.mysql_version < (10, 5))
    else self.connection.mysql_is_mariadb
)
DatabaseFeatures.can_return_rows_from_bulk_insert = property(
    lambda self: False
    if (self.connection.mysql_is_mariadb and self.connection.mysql_version < (10, 5))
    else self.can_return_columns_from_insert
)
