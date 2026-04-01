import sys
sys.path.insert(0, '.')
from app import main
from app.models import User

print('routers count:', len([r for r in main.app.router.routes]))
print('User has is_admin:', hasattr(User, 'is_admin'))
