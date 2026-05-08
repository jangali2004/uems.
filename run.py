# =============================================================================
# run.py — Application Entry Point
# =============================================================================
# Run with:  python run.py
# =============================================================================

import os
from app import create_app

app = create_app(os.environ.get('FLASK_ENV', 'development'))

if __name__ == '__main__':
    print("=" * 60)
    print("  University Events Management System")
    print("  http://127.0.0.1:5000")
    print("  Default admin: admin@university.edu / Admin@1234")
    print("=" * 60)
    app.run(debug=True, host='0.0.0.0', port=5000)
