from setuptools import setup
import os
from glob import glob

package_name = 'object_tracker'

setup(
    name=package_name,
    version='0.0.1',
    packages=[package_name],
    data_files=[
        ('share/ament_index/resource_index/packages',
            ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
        (os.path.join('share', package_name, 'launch'),
            glob('launch/*.py')),
        (os.path.join('share', package_name, 'worlds'),
            glob('worlds/*.sdf')),
        (os.path.join('share', package_name, 'models', 'tracker_bot'),
            glob('models/tracker_bot/*')),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='anant',
    maintainer_email='anant@todo.todo',
    description='Object tracking robot',
    license='MIT',
    tests_require=['pytest'],
    entry_points={
        'console_scripts': [
            'image_processor   = object_tracker.image_processor:main',
            'motion_controller = object_tracker.motion_controller:main',
        ],
    },
)