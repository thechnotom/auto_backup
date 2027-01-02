class BackupDetails:

    src = None  # Source file or directory
    dest = None  # Destination file or directory

    init_mod_timestamp = None  # Timestamp of source before any operations occur
    pre_backup_mod_timestamp = None  # Timestamp of source immediately before backup (only if a backup takes place)
    last_mod_timestamp = None  # Timestamp of the previous backup attempt

    start_time = None  # Start time of the backup
    end_time = None  # End tome of the backup

    start_timestamp = None  # Timestamp at the start of the backup
    end_timestamp = None  # Timestamp at the end of the backup

    skipped = None  # Whether the backup was skipped
    backup_result = None  # Result of the backup
    result = None  # Overall result
    code = None  # Code for result (see constants.py)