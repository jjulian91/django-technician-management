"""
Setup file for technician_management package
"""
from setuptools import setup, find_packages
from pathlib import Path

# Read the README file
this_directory = Path(__file__).parent
long_description = (this_directory / "README.md").read_text() if (this_directory / "README.md").exists() else ""

setup(
    name='django-technician-management',
    version='0.1.0',
    description='A reusable Django app for technician/employee management',
    long_description=long_description,
    long_description_content_type='text/markdown',
    author='Your Name',
    author_email='your.email@example.com',
    url='https://github.com/jjulian91/django-technician-management',
    # For Git installation, use:
    # pip install git+https://github.com/jjulian91/django-technician-management.git
    # For private repos, use SSH or tokens:
    # pip install git+ssh://git@github.com:jjulian91/django-technician-management.git
    packages=find_packages(),
    include_package_data=True,
    install_requires=[
        'Django>=3.2,<5.0',
        'pytz>=2021.1',
    ],
    extras_require={
        'auditlog': ['django-auditlog>=2.0.0'],
        'phone': ['django-phone-field>=1.0.0'],
        'emoji': ['emoji>=2.0.0'],
        'generics': ['django-generics-framework @ git+https://github.com/jjulian91/django-generics-framework.git'],
        'settings': ['django-settings-management @ git+https://github.com/jjulian91/django-settings-management.git'],
        'invoice': ['django-invoice-management @ git+https://github.com/jjulian91/django-invoice-management.git'],
    },
    classifiers=[
        'Development Status :: 3 - Alpha',
        'Framework :: Django',
        'Framework :: Django :: 3.2',
        'Framework :: Django :: 4.0',
        'Framework :: Django :: 4.1',
        'Framework :: Django :: 4.2',
        'Intended Audience :: Developers',
        'License :: OSI Approved :: MIT License',
        'Operating System :: OS Independent',
        'Programming Language :: Python',
        'Programming Language :: Python :: 3',
        'Programming Language :: Python :: 3.8',
        'Programming Language :: Python :: 3.9',
        'Programming Language :: Python :: 3.10',
        'Programming Language :: Python :: 3.11',
        'Topic :: Internet :: WWW/HTTP',
        'Topic :: Internet :: WWW/HTTP :: Dynamic Content',
    ],
    python_requires='>=3.8',
)

