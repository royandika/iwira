"""Dynamic role- and permission-based sidebar navigation builder for the TailAdmin dashboard."""

from django.urls import reverse

from apps.accounts.models import User


SIDEBAR_CONFIG = {
    User.Role.ADMIN: [
        {
            'group_label': 'ADMINISTRATION',
            'items': [
                {
                    'label': 'Dashboard',
                    'url_name': 'dashboard:admin_home',
                    'active_keys': ['admin_home'],
                    'icon': 'grid',
                    'required_perms': (),
                },
                {
                    'label': 'Users',
                    'url_name': 'dashboard:users',
                    'active_keys': ['users'],
                    'icon': 'users',
                    'required_perms': ('accounts.manage_users',),
                },
                {
                    'label': 'System Settings',
                    'url_name': 'dashboard:settings',
                    'active_keys': ['settings'],
                    'icon': 'settings',
                    'required_perms': ('accounts.manage_users',),
                },
                {
                    'label': 'Activity Logs',
                    'url_name': 'dashboard:activity_logs',
                    'active_keys': ['activity_logs'],
                    'icon': 'logs',
                    'required_perms': ('accounts.manage_users',),
                },
                {
                    'label': 'Messages',
                    'url_name': 'dashboard:messages',
                    'active_keys': ['messages'],
                    'icon': 'mail',
                    'required_perms': (),
                },
                {
                    'label': 'Notifications',
                    'url_name': 'dashboard:notifications',
                    'active_keys': ['notifications'],
                    'icon': 'megaphone',
                    'required_perms': (),
                },
            ],
        },
    ],
    User.Role.PUBLISHER: [
        {
            'group_label': 'PUBLISHER PORTAL',
            'items': [
                {
                    'label': 'Dashboard',
                    'url_name': 'dashboard:publisher_home',
                    'active_keys': ['publisher_home'],
                    'icon': 'grid',
                    'required_perms': ('accounts.manage_publisher_data',),
                },
                {
                    'label': 'Books',
                    'url_name': 'dashboard:books',
                    'active_keys': ['books', 'isbn'],
                    'icon': 'book',
                    'required_perms': ('accounts.manage_publisher_data',),
                },
                {
                    'label': 'Catalog',
                    'url_name': 'dashboard:catalog',
                    'active_keys': ['catalog', 'catalog_manage', 'sales_channels'],
                    'icon': 'tag',
                    'required_perms': ('accounts.manage_publisher_data',),
                },
                {
                    'label': 'Categories',
                    'url_name': 'dashboard:categories',
                    'active_keys': ['categories'],
                    'icon': 'tag',
                    'required_perms': ('accounts.manage_publisher_data',),
                },
                {
                    'label': 'Articles',
                    'url_name': 'dashboard:articles',
                    'active_keys': ['articles', 'announcements'],
                    'icon': 'megaphone',
                    'required_perms': ('accounts.manage_publisher_data',),
                },
                {
                    'label': 'Submissions',
                    'url_name': 'dashboard:submissions',
                    'active_keys': ['submissions', 'submission_detail'],
                    'icon': 'inbox',
                    'required_perms': ('accounts.manage_publisher_data',),
                },
                {
                    'label': 'Editors',
                    'url_name': 'dashboard:editors',
                    'active_keys': ['editors'],
                    'icon': 'shield',
                    'required_perms': ('accounts.assign_editors',),
                },
                {
                    'label': 'Authors',
                    'url_name': 'dashboard:authors',
                    'active_keys': ['authors'],
                    'icon': 'users',
                    'required_perms': ('accounts.manage_publisher_data',),
                },
                {
                    'label': 'Messages',
                    'url_name': 'dashboard:messages',
                    'active_keys': ['messages'],
                    'icon': 'mail',
                    'required_perms': (),
                },
                {
                    'label': 'Notifications',
                    'url_name': 'dashboard:notifications',
                    'active_keys': ['notifications'],
                    'icon': 'megaphone',
                    'required_perms': (),
                },
            ],
        },
    ],
    User.Role.EDITOR: [
        {
            'group_label': 'EDITORIAL PORTAL',
            'items': [
                {
                    'label': 'Dashboard',
                    'url_name': 'dashboard:editor_home',
                    'active_keys': ['editor_home'],
                    'icon': 'grid',
                    'required_perms': ('accounts.review_submissions',),
                },
                {
                    'label': 'Assigned Submissions',
                    'url_name': 'dashboard:editor_submissions',
                    'active_keys': ['editor_submissions', 'editor_submission_detail'],
                    'icon': 'inbox',
                    'required_perms': ('accounts.review_submissions',),
                },
                {
                    'label': 'Reviews',
                    'url_name': 'dashboard:editor_reviews',
                    'active_keys': ['editor_reviews'],
                    'icon': 'document',
                    'required_perms': ('accounts.review_submissions',),
                },
                {
                    'label': 'Messages',
                    'url_name': 'dashboard:messages',
                    'active_keys': ['messages'],
                    'icon': 'mail',
                    'required_perms': (),
                },
                {
                    'label': 'Notifications',
                    'url_name': 'dashboard:notifications',
                    'active_keys': ['notifications'],
                    'icon': 'megaphone',
                    'required_perms': (),
                },
            ],
        },
    ],
    User.Role.AUTHOR: [
        {
            'group_label': 'AUTHOR PORTAL',
            'items': [
                {
                    'label': 'Dashboard',
                    'url_name': 'dashboard:author_home',
                    'active_keys': ['author_home'],
                    'icon': 'grid',
                    'required_perms': ('accounts.submit_manuscript',),
                },
                {
                    'label': 'My Submissions',
                    'url_name': 'dashboard:my_submissions',
                    'active_keys': ['my_submissions', 'my_submission_detail'],
                    'icon': 'inbox',
                    'required_perms': ('accounts.submit_manuscript',),
                },
                {
                    'label': 'Submit Manuscript',
                    'url_name': 'dashboard:submit_manuscript',
                    'active_keys': ['submit_manuscript'],
                    'icon': 'upload',
                    'required_perms': ('accounts.submit_manuscript',),
                },
                {
                    'label': 'Messages',
                    'url_name': 'dashboard:messages',
                    'active_keys': ['messages'],
                    'icon': 'mail',
                    'required_perms': (),
                },
                {
                    'label': 'Notifications',
                    'url_name': 'dashboard:notifications',
                    'active_keys': ['notifications'],
                    'icon': 'megaphone',
                    'required_perms': (),
                },
                {
                    'label': 'Profile',
                    'url_name': 'dashboard:profile',
                    'active_keys': ['profile'],
                    'icon': 'user',
                    'required_perms': (),
                },
            ],
        },
    ],
}


OTHER_SIDEBAR_ITEMS = [
    {
        'label': 'Website Settings',
        'url_name': 'dashboard:website_seo_settings',
        'active_keys': ['website_seo_settings', 'page_contents', 'page_content_edit'],
        'icon': 'settings',
        'roles': (User.Role.PUBLISHER,),
        'required_perms': ('accounts.manage_publisher_data',),
        'children': [
            {
                'label': 'Metadata & SEO',
                'url_name': 'dashboard:website_seo_settings',
                'active_keys': ['website_seo_settings'],
                'active_slug': 'seo',
            },
            {
                'label': 'About Us',
                'url_name': 'dashboard:page_content_edit',
                'url_kwargs': {'page_slug': 'tentang-kami'},
                'active_keys': ['page_content_edit'],
                'active_slug': 'tentang-kami',
            },
            {
                'label': 'Services',
                'url_name': 'dashboard:page_content_edit',
                'url_kwargs': {'page_slug': 'layanan'},
                'active_keys': ['page_content_edit'],
                'active_slug': 'layanan',
            },
            {
                'label': 'Author Guide',
                'url_name': 'dashboard:page_content_edit',
                'url_kwargs': {'page_slug': 'panduan-penulis'},
                'active_keys': ['page_content_edit'],
                'active_slug': 'panduan-penulis',
            },
        ],
    },
    {
        'label': 'Public Website',
        'url_name': 'public:home',
        'active_keys': (),
        'icon': 'globe',
        'required_perms': (),
    },
]


def _user_has_all_perms(user, perms):
    if user.is_superuser:
        return True
    return all(user.has_perm(perm) for perm in perms)


def _user_matches_roles(user, roles):
    if not roles:
        return True
    effective_role = User.Role.ADMIN if user.is_superuser else getattr(user, 'role', User.Role.AUTHOR)
    return effective_role in roles


def _resolve_sidebar_item(item):
    """Build a template-ready sidebar item dictionary with resolved URLs and optional children."""
    resolved = {
        **item,
        'url': reverse(item['url_name'], kwargs=item.get('url_kwargs')),
    }
    if item.get('children'):
        resolved['children'] = [_resolve_sidebar_item(child) for child in item['children']]
    return resolved


def _filter_sidebar_items(user, raw_items):
    return [
        _resolve_sidebar_item(item)
        for item in raw_items
        if _user_matches_roles(user, item.get('roles'))
        and _user_has_all_perms(user, item.get('required_perms', ()))
    ]


def get_sidebar_groups_for_user(user):
    """Build filtered sidebar menu groups according to user role and permissions."""
    if not getattr(user, 'is_authenticated', False):
        return []

    effective_role = User.Role.ADMIN if user.is_superuser else getattr(user, 'role', User.Role.AUTHOR)
    role_groups = SIDEBAR_CONFIG.get(effective_role, SIDEBAR_CONFIG[User.Role.AUTHOR])

    visible_groups = []
    for group in role_groups:
        items = _filter_sidebar_items(user, group['items'])
        if items:
            visible_groups.append({
                'group_label': group['group_label'],
                'items': items,
            })
    return visible_groups


def get_other_sidebar_items_for_user(user):
    """Build filtered items for the 'OTHERS' sidebar section."""
    if not getattr(user, 'is_authenticated', False):
        return []
    return _filter_sidebar_items(user, OTHER_SIDEBAR_ITEMS)
