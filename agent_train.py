import ast
import hashlib
import json
import operator
import re
import sqlite3
from typing import Any, Callable, Dict, List, Optional, Set, Tuple
from pydantic import BaseModel, Field, ValidationError
from groq import Groq

