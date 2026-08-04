from setuptools import setup, find_packages

setup(
    name="vidforge",
    version="0.2.0",
    author="Sundar Adhikari",
    author_email="sundaradh.dev@gmail.com",
    description="A powerful Python framework for fully automated AI video generation.",
    long_description=open("README.md").read(),
    long_description_content_type="text/markdown",
    url="https://github.com/sundaradh/vidforge",
    packages=find_packages(),
    install_requires=[
        "moviepy==1.0.3",
        "requests>=2.28.0",
        "numpy>=1.21.0",
        "scipy>=1.7.0",
        "python-dotenv>=0.20.0",
        "edge-tts>=6.1.0",
        "Pillow>=9.0.0",
        "Flask>=2.0.0",
    ],
    classifiers=[
        "Programming Language :: Python :: 3",
        "License :: OSI Approved :: MIT License",
        "Operating System :: OS Independent",
    ],
    python_requires=">=3.8",
    include_package_data=True,
    entry_points={
        "console_scripts": [
            "vidforge=vidforge.cli:main",
            "vidforge-web=vidforge.web:main",
        ]
    },
)
