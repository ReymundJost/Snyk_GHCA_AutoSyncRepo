#!/bin/bash

# This script provides a convenient way to run the auto_import_snyk.py tool.
# It automatically loads environment variables from a .env file if it exists.

# Check for a .env file and source it if it exists
if [ -f .env ]; then
  echo "Found .env file. Loading environment variables..."
  export $(cat .env | sed 's/#.*//g' | xargs)
fi

echo "Starting the Snyk auto-import script..."
echo ""

# Run the python script
python auto_import_snyk.py

echo ""
echo "Script execution finished."
