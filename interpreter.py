import sys
import math
import random
import re
import inspect
from datetime import datetime, timedelta
import esprima


CURRENT_INTERPRETER = None

# Define JSUndefined singleton
class JSUndefined:
    def __str__(self):
        return "undefined"
    def __repr__(self):
        return "undefined"
    def __eq__(self, other):
        return isinstance(other, JSUndefined)

UNDEFINED = JSUndefined()

# Define JSNull singleton
class JSNull:
    def __str__(self):
        return "null"
    def __repr__(self):
        return "null"
    def __eq__(self, other):
        return isinstance(other, JSNull)

NULL = JSNull()






# JS Coercion Helpers
def js_to_string(val):
    if val is UNDEFINED:
        return "undefined"
    if val is NULL or val is None:
        return "null"
    if val is True:
        return "true"
    if val is False:
        return "false"
    if isinstance(val, (int, float)):
        import math
        if math.isnan(val):
            return "NaN"
        if val == float('inf'):
            return "Infinity"
        if val == float('-inf'):
            return "-Infinity"
        # If it's a float representing an integer, output as integer
        if isinstance(val, float) and val.is_integer():
            return str(int(val))
        return str(val)
    if isinstance(val, JSSymbol):
        return str(val)
    if isinstance(val, JSObject):
        return str(val)
    return str(val)


def js_to_number(val):
    if val is UNDEFINED:
        return float('nan')
    if val is NULL or val is None:
        return 0
    if val is True:
        return 1
    if val is False:
        return 0
    if isinstance(val, (int, float)):
        return val
    if isinstance(val, str):
        s = val.strip()
        if not s:
            return 0
        try:
            if '0x' in s.lower():
                # Hexadecimal
                sign = -1 if s.startswith('-') else 1
                clean_s = s.replace('-', '').replace('+', '').strip()
                return sign * int(clean_s, 16)
            if '.' in s or 'e' in s.lower():
                return float(s)
            else:
                return int(s)
        except ValueError:
            return float('nan')
    if isinstance(val, JSArray):
        return js_to_number(js_to_string(val))
    if isinstance(val, JSObject):
        return float('nan')
    return float('nan')


def js_to_boolean(val):
    if val is UNDEFINED or val is NULL or val is None:
        return False
    if val is True:
        return True
    if val is False:
        return False
    if isinstance(val, (int, float)):
        if val == 0 or math.isnan(val):
            return False
        return True
    if isinstance(val, str):
        return len(val) > 0
    if isinstance(val, JSObject):
        return True
    return bool(val)


def js_strict_equals(a, b):
    # NaN is not equal to anything
    if isinstance(a, float) and math.isnan(a):
        return False
    if isinstance(b, float) and math.isnan(b):
        return False
    # If both are numbers, compare their numerical value
    if isinstance(a, (int, float)) and not isinstance(a, bool) and isinstance(b, (int, float)) and not isinstance(b, bool):
        return a == b
    if type(a) != type(b):
        return False
    if isinstance(a, JSObject):
        return a is b
    return a == b


def js_loose_equals(a, b):
    if isinstance(a, float) and math.isnan(a):
        return False
    if isinstance(b, float) and math.isnan(b):
        return False

    # 1. Same types
    if type(a) == type(b) or (isinstance(a, (int, float)) and not isinstance(a, bool) and isinstance(b, (int, float)) and not isinstance(b, bool)):
        return js_strict_equals(a, b)

    # 2. null and undefined are loosely equal
    if (a is NULL or a is UNDEFINED or a is None) and (b is NULL or b is UNDEFINED or b is None):
        return True

    # 3. String and Number
    if isinstance(a, (int, float)) and isinstance(b, str):
        return js_loose_equals(a, js_to_number(b))
    if isinstance(a, str) and isinstance(b, (int, float)):
        return js_loose_equals(js_to_number(a), b)

    # 4. Boolean and anything
    if isinstance(a, bool):
        return js_loose_equals(1 if a else 0, b)
    if isinstance(b, bool):
        return js_loose_equals(a, 1 if b else 0)

    # 5. Object and Primitive
    if isinstance(a, JSObject) and isinstance(b, (str, int, float)):
        return js_loose_equals(js_to_string(a), b)
    if isinstance(a, (str, int, float)) and isinstance(b, JSObject):
        return js_loose_equals(a, js_to_string(b))

    return False


# JS Operator Implementations
def js_add(a, b):
    # If either is object, convert to primitive string/number
    pa = js_to_string(a) if isinstance(a, JSObject) else a
    pb = js_to_string(b) if isinstance(b, JSObject) else b
    if isinstance(pa, str) or isinstance(pb, str):
        return js_to_string(pa) + js_to_string(pb)
    return js_to_number(pa) + js_to_number(pb)

def js_sub(a, b): return js_to_number(a) - js_to_number(b)
def js_mul(a, b): return js_to_number(a) * js_to_number(b)
def js_div(a, b):
    num = js_to_number(a)
    den = js_to_number(b)
    if den == 0:
        if num == 0: return float('nan')
        return float('inf') if num > 0 else float('-inf')
    return num / den

def js_mod(a, b):
    num = js_to_number(a)
    den = js_to_number(b)
    if den == 0 or math.isnan(num) or math.isnan(den):
        return float('nan')
    # JS style modulo (remainder, can be negative)
    # Python % returns result with sign of divisor; we want sign of dividend
    return math.copysign(abs(num) % abs(den), num)

def js_pow(a, b): return js_to_number(a) ** js_to_number(b)

def js_math_round(x):
    num = js_to_number(x)
    if math.isnan(num) or math.isinf(num):
        return num
    floor_val = math.floor(num)
    diff = num - floor_val
    if diff >= 0.5:
        return floor_val + 1
    return floor_val

def js_lt(a, b):
    if isinstance(a, str) and isinstance(b, str):
        return a < b
    return js_to_number(a) < js_to_number(b)

def js_lte(a, b):
    if isinstance(a, str) and isinstance(b, str):
        return a <= b
    return js_to_number(a) <= js_to_number(b)

def js_gt(a, b):
    if isinstance(a, str) and isinstance(b, str):
        return a > b
    return js_to_number(a) > js_to_number(b)

def js_gte(a, b):
    if isinstance(a, str) and isinstance(b, str):
        return a >= b
    return js_to_number(a) >= js_to_number(b)


# Environment class for variable scope
class Environment:
    def __init__(self, parent=None, is_block_scope=False):
        self.bindings = {}
        self.is_const = set()
        self.parent = parent
        self.is_block_scope = is_block_scope

    def lookup(self, name):
        if name in self.bindings:
            return self
        if self.parent:
            return self.parent.lookup(name)
        return None

    def define(self, name, value, is_const=False):
        self.bindings[name] = value
        if is_const:
            self.is_const.add(name)

    def define_var(self, name, value):
        # var declarations traverse up past block scopes to nearest function/global scope
        curr = self
        while curr.parent and curr.is_block_scope:
            curr = curr.parent
        curr.bindings[name] = value

    def assign(self, name, value):
        env = self.lookup(name)
        if env:
            if name in env.is_const:
                raise TypeError(f"Assignment to constant variable '{name}'")
            env.bindings[name] = value
        else:
            # Assign to global scope if not declared (non-strict mode)
            global_env = self
            while global_env.parent:
                global_env = global_env.parent
            global_env.bindings[name] = value


# JS General Object
class JSObject:
    def __init__(self, properties=None):
        self.properties = properties if properties is not None else {}

    def get_prop(self, key):
        if key in self.properties:
            return self.properties[key]
        if CURRENT_INTERPRETER:
            obj_class = CURRENT_INTERPRETER.global_env.bindings.get('Object')
            if obj_class:
                proto = obj_class.get_prop('prototype')
                if proto and proto is not self:
                    val = proto.properties.get(key, UNDEFINED)
                    if val is not UNDEFINED:
                        return val
        return UNDEFINED

    def set_prop(self, key, value):
        self.properties[key] = value

    def __str__(self):
        return "[object Object]"

    def __repr__(self):
        return f"JSObject({self.properties})"


# JS Built-in Function Wrapper
class JSBuiltinFunction(JSObject):
    def __init__(self, py_func, name=None):
        super().__init__()
        self.py_func = py_func
        self.name = name or py_func.__name__
        try:
            self.sig = inspect.signature(py_func)
        except ValueError:
            self.sig = None

    def invoke(self, args, interpreter, this_val=None, is_constructor=False):
        kwargs = {}
        if self.sig:
            params = self.sig.parameters
            has_var_keyword = any(p.kind == inspect.Parameter.VAR_KEYWORD for p in params.values())
            if has_var_keyword:
                kwargs['interpreter'] = interpreter
                kwargs['is_constructor'] = is_constructor
                kwargs['this_val'] = this_val
            else:
                if 'interpreter' in params:
                    kwargs['interpreter'] = interpreter
                if 'is_constructor' in params:
                    kwargs['is_constructor'] = is_constructor
                if 'this_val' in params:
                    kwargs['this_val'] = this_val
        else:
            try:
                return self.py_func(*args, interpreter=interpreter, this_val=this_val, is_constructor=is_constructor)
            except TypeError:
                try:
                    return self.py_func(*args, interpreter=interpreter, is_constructor=is_constructor)
                except TypeError:
                    try:
                        return self.py_func(*args, interpreter=interpreter)
                    except TypeError:
                        return self.py_func(*args)
        return self.py_func(*args, **kwargs)

    def __str__(self):
        return f"function {self.name}() {{ [native code] }}"

    def __repr__(self):
        return self.__str__()
class DOMStub(JSObject):
    def __init__(self, name="DOMStub"):
        super().__init__()
        self.name = name
        self.set_prop('addEventListener', JSBuiltinFunction(lambda *args, **kwargs: UNDEFINED, 'addEventListener'))
        self.set_prop('appendChild', JSBuiltinFunction(lambda *args, **kwargs: UNDEFINED, 'appendChild'))
        self.set_prop('value', "")
        self.set_prop('textContent', "")
        self.set_prop('innerHTML', "")
        
        classList = JSObject()
        classList.set_prop('add', JSBuiltinFunction(lambda *args, **kwargs: UNDEFINED, 'add'))
        classList.set_prop('remove', JSBuiltinFunction(lambda *args, **kwargs: UNDEFINED, 'remove'))
        classList.set_prop('toggle', JSBuiltinFunction(lambda *args, **kwargs: False, 'toggle'))
        classList.set_prop('contains', JSBuiltinFunction(lambda *args, **kwargs: False, 'contains'))
        self.set_prop('classList', classList)
# Define JSSymbol class
class JSSymbol(JSObject):
    def __init__(self, description=""):
        super().__init__()
        self.description = description
    def get_prop(self, key):
        if key == 'toString':
            return JSBuiltinFunction(lambda *args, **kwargs: str(self), 'toString')
        return super().get_prop(key)
    def __str__(self):
        return f"Symbol({self.description})"
    def __repr__(self):
        return self.__str__()


# JS Array Object
class JSArray(JSObject):
    def __init__(self, elements=None):
        super().__init__()
        self.elements = list(elements) if elements is not None else []

    def get_prop(self, key):
        if key == 'length':
            return len(self.elements)
        if isinstance(key, int):
            if 0 <= key < len(self.elements):
                return self.elements[key]
            return UNDEFINED
        if isinstance(key, str) and key.isdigit():
            idx = int(key)
            if 0 <= idx < len(self.elements):
                return self.elements[idx]
            return UNDEFINED
        val = super().get_prop(key)
        if val is not UNDEFINED:
            return val
        if CURRENT_INTERPRETER:
            arr_class = CURRENT_INTERPRETER.global_env.bindings.get('Array')
            if arr_class:
                proto = arr_class.get_prop('prototype')
                if proto:
                    method = proto.get_prop(key)
                    if method is not UNDEFINED:
                        return method
        return UNDEFINED

    def set_prop(self, key, value):
        if key == 'length':
            new_len = int(js_to_number(value))
            if new_len < len(self.elements):
                self.elements = self.elements[:new_len]
            elif new_len > len(self.elements):
                self.elements.extend([UNDEFINED] * (new_len - len(self.elements)))
            return

        if isinstance(key, int) or (isinstance(key, str) and key.isdigit()):
            idx = int(key)
            if idx >= len(self.elements):
                self.elements.extend([UNDEFINED] * (idx - len(self.elements) + 1))
            self.elements[idx] = value
            return

        super().set_prop(key, value)

    # Array Methods
    def push(self, *args):
        for arg in args:
            self.elements.append(arg)
        return len(self.elements)

    def pop(self):
        if not self.elements:
            return UNDEFINED
        return self.elements.pop()

    def shift(self):
        if not self.elements:
            return UNDEFINED
        return self.elements.pop(0)

    def unshift(self, *args):
        self.elements = list(args) + self.elements
        return len(self.elements)

    def slice_method(self, start=UNDEFINED, end=UNDEFINED):
        length = len(self.elements)
        s = 0
        if start is not UNDEFINED:
            s = int(js_to_number(start))
            if s < 0: s = max(length + s, 0)
            else: s = min(s, length)
        
        e = length
        if end is not UNDEFINED:
            e = int(js_to_number(end))
            if e < 0: e = max(length + e, 0)
            else: e = min(e, length)
        return JSArray(self.elements[s:e])

    def splice_method(self, start, delete_count=UNDEFINED, *items):
        length = len(self.elements)
        s = int(js_to_number(start))
        if s < 0: s = max(length + s, 0)
        else: s = min(s, length)

        if delete_count is UNDEFINED:
            dc = length - s
        else:
            dc = max(int(js_to_number(delete_count)), 0)
            dc = min(dc, length - s)

        deleted = self.elements[s:s+dc]
        self.elements[s:s+dc] = list(items)
        return JSArray(deleted)

    def concat(self, *args):
        res = list(self.elements)
        for arg in args:
            if isinstance(arg, JSArray):
                res.extend(arg.elements)
            else:
                res.append(arg)
        return JSArray(res)

    def includes(self, search_element, from_index=0):
        length = len(self.elements)
        idx = int(js_to_number(from_index))
        if idx < 0: idx = max(length + idx, 0)
        for i in range(idx, length):
            if js_strict_equals(self.elements[i], search_element):
                return True
        return False

    def indexOf(self, search_element, from_index=0):
        length = len(self.elements)
        idx = int(js_to_number(from_index))
        if idx < 0: idx = max(length + idx, 0)
        for i in range(idx, length):
            if js_strict_equals(self.elements[i], search_element):
                return i
        return -1

    def lastIndexOf(self, search_element, from_index=UNDEFINED):
        length = len(self.elements)
        if length == 0:
            return -1
        if from_index is UNDEFINED:
            idx = length - 1
        else:
            idx = int(js_to_number(from_index))
            if idx < 0:
                idx = length + idx
            idx = min(idx, length - 1)
        for i in range(idx, -1, -1):
            if 0 <= i < len(self.elements) and js_strict_equals(self.elements[i], search_element):
                return i
        return -1

    def flat(self, depth=UNDEFINED):
        d = 1
        if depth is not UNDEFINED:
            val = js_to_number(depth)
            if isinstance(val, float) and math.isnan(val):
                d = 0
            else:
                d = float('inf') if val == float('inf') else int(val)
        
        def flatten(arr, cur_depth):
            if cur_depth <= 0:
                return list(arr.elements) if isinstance(arr, JSArray) else [arr]
            res = []
            if isinstance(arr, JSArray):
                for x in arr.elements:
                    if x is UNDEFINED:
                        continue
                    if isinstance(x, JSArray):
                        res.extend(flatten(x, cur_depth - 1))
                    else:
                        res.append(x)
            else:
                res.append(arr)
            return res
            
        return JSArray(flatten(self, d))

    def reverse(self):
        self.elements.reverse()
        return self

    def join(self, separator=UNDEFINED):
        sep = "," if separator is UNDEFINED or separator is None else js_to_string(separator)
        def element_str(x):
            if x is UNDEFINED or x is NULL or x is None:
                return ""
            return js_to_string(x)
        return sep.join(element_str(x) for x in self.elements)

    def sort_method(self, compare_fn=UNDEFINED, interpreter=None):
        if compare_fn is not UNDEFINED and compare_fn is not None:
            from functools import cmp_to_key
            def custom_compare(a, b):
                res = interpreter.call_function(compare_fn, [a, b])
                return int(js_to_number(res))
            self.elements.sort(key=cmp_to_key(custom_compare))
        else:
            self.elements.sort(key=js_to_string)
        return self

    def map_method(self, callback, this_arg=UNDEFINED, interpreter=None):
        res = []
        for i, x in enumerate(self.elements):
            val = interpreter.call_function(callback, [x, i, self], this_val=this_arg)
            res.append(val)
        return JSArray(res)

    def filter_method(self, callback, this_arg=UNDEFINED, interpreter=None):
        res = []
        for i, x in enumerate(self.elements):
            val = interpreter.call_function(callback, [x, i, self], this_val=this_arg)
            if js_to_boolean(val):
                res.append(x)
        return JSArray(res)

    def reduce_method(self, callback, initial_value=UNDEFINED, interpreter=None):
        if len(self.elements) == 0 and initial_value is UNDEFINED:
            raise TypeError("Reduce of empty array with no initial value")
        
        start_idx = 0
        accumulator = initial_value
        if initial_value is UNDEFINED:
            accumulator = self.elements[0]
            start_idx = 1
            
        for i in range(start_idx, len(self.elements)):
            accumulator = interpreter.call_function(callback, [accumulator, self.elements[i], i, self])
        return accumulator

    def find_method(self, callback, this_arg=UNDEFINED, interpreter=None):
        for i, x in enumerate(self.elements):
            val = interpreter.call_function(callback, [x, i, self], this_val=this_arg)
            if js_to_boolean(val):
                return x
        return UNDEFINED

    def some_method(self, callback, this_arg=UNDEFINED, interpreter=None):
        for i, x in enumerate(self.elements):
            val = interpreter.call_function(callback, [x, i, self], this_val=this_arg)
            if js_to_boolean(val):
                return True
        return False

    def every_method(self, callback, this_arg=UNDEFINED, interpreter=None):
        for i, x in enumerate(self.elements):
            val = interpreter.call_function(callback, [x, i, self], this_val=this_arg)
            if not js_to_boolean(val):
                return False
        return True

    def forEach_method(self, callback, this_arg=UNDEFINED, interpreter=None):
        for i, x in enumerate(self.elements):
            interpreter.call_function(callback, [x, i, self], this_val=this_arg)
        return UNDEFINED

    def __str__(self):
        return self.join()

    def __repr__(self):
        return f"JSArray({self.elements})"


def js_date_normalize(y, m, d, h, mi, s, ms):
    year_offset = m // 12
    norm_m = m % 12
    y = y + year_offset
    python_month = norm_m + 1
    y = max(1, min(y, 9999))
    base_dt = datetime(y, python_month, 1, 0, 0, 0)
    delta = timedelta(days=d-1, hours=h, minutes=mi, seconds=s, milliseconds=ms)
    return base_dt + delta


# JS Date Object Wrapper
class JSDate(JSObject):
    def __init__(self, dt=None):
        super().__init__()
        self.dt = dt if dt is not None else datetime.now()
        self._init_methods()

    def _init_methods(self):
        self.set_prop('getTime', JSBuiltinFunction(lambda interpreter=None: self.dt.timestamp() * 1000.0, 'getTime'))
        self.set_prop('getFullYear', JSBuiltinFunction(lambda interpreter=None: self.dt.year, 'getFullYear'))
        self.set_prop('getMonth', JSBuiltinFunction(lambda interpreter=None: self.dt.month - 1, 'getMonth'))
        self.set_prop('getDate', JSBuiltinFunction(lambda interpreter=None: self.dt.day, 'getDate'))
        self.set_prop('getDay', JSBuiltinFunction(lambda interpreter=None: (self.dt.weekday() + 1) % 7, 'getDay'))
        self.set_prop('getHours', JSBuiltinFunction(lambda interpreter=None: self.dt.hour, 'getHours'))
        self.set_prop('getMinutes', JSBuiltinFunction(lambda interpreter=None: self.dt.minute, 'getMinutes'))
        self.set_prop('getSeconds', JSBuiltinFunction(lambda interpreter=None: self.dt.second, 'getSeconds'))
        self.set_prop('getMilliseconds', JSBuiltinFunction(lambda interpreter=None: self.dt.microsecond // 1000, 'getMilliseconds'))
        self.set_prop('toISOString', JSBuiltinFunction(lambda interpreter=None: self.dt.isoformat() + 'Z', 'toISOString'))
        self.set_prop('toString', JSBuiltinFunction(lambda interpreter=None: self.dt.strftime('%a %b %d %Y %H:%M:%S GMT'), 'toString'))
        
        self.set_prop('setTime', JSBuiltinFunction(lambda time_val, *args, **kwargs: self.set_time(time_val), 'setTime'))
        self.set_prop('setFullYear', JSBuiltinFunction(lambda *args, **kwargs: self.set_full_year(*args), 'setFullYear'))
        self.set_prop('setMonth', JSBuiltinFunction(lambda *args, **kwargs: self.set_month(*args), 'setMonth'))
        self.set_prop('setDate', JSBuiltinFunction(lambda *args, **kwargs: self.set_date(*args), 'setDate'))
        self.set_prop('setHours', JSBuiltinFunction(lambda *args, **kwargs: self.set_hours(*args), 'setHours'))
        self.set_prop('setMinutes', JSBuiltinFunction(lambda *args, **kwargs: self.set_minutes(*args), 'setMinutes'))
        self.set_prop('setSeconds', JSBuiltinFunction(lambda *args, **kwargs: self.set_seconds(*args), 'setSeconds'))
        self.set_prop('setMilliseconds', JSBuiltinFunction(lambda *args, **kwargs: self.set_milliseconds(*args), 'setMilliseconds'))

    def set_time(self, time_val):
        val = js_to_number(time_val)
        try:
            epoch_local = datetime.fromtimestamp(0)
        except Exception:
            epoch_local = datetime(1970, 1, 1)
        self.dt = epoch_local + timedelta(milliseconds=val)
        return self.dt.timestamp() * 1000.0

    def set_full_year(self, *args):
        if not args:
            return self.dt.timestamp() * 1000.0
        y = self.dt.year
        m = self.dt.month - 1
        d = self.dt.day
        h = self.dt.hour
        mi = self.dt.minute
        s = self.dt.second
        ms = self.dt.microsecond // 1000
        
        y = int(js_to_number(args[0]))
        if len(args) > 1:
            m = int(js_to_number(args[1]))
        if len(args) > 2:
            d = int(js_to_number(args[2]))
            
        self.dt = js_date_normalize(y, m, d, h, mi, s, ms)
        return self.dt.timestamp() * 1000.0

    def set_month(self, *args):
        if not args:
            return self.dt.timestamp() * 1000.0
        y = self.dt.year
        m = self.dt.month - 1
        d = self.dt.day
        h = self.dt.hour
        mi = self.dt.minute
        s = self.dt.second
        ms = self.dt.microsecond // 1000
        
        m = int(js_to_number(args[0]))
        if len(args) > 1:
            d = int(js_to_number(args[1]))
            
        self.dt = js_date_normalize(y, m, d, h, mi, s, ms)
        return self.dt.timestamp() * 1000.0

    def set_date(self, *args):
        if not args:
            return self.dt.timestamp() * 1000.0
        y = self.dt.year
        m = self.dt.month - 1
        d = self.dt.day
        h = self.dt.hour
        mi = self.dt.minute
        s = self.dt.second
        ms = self.dt.microsecond // 1000
        
        d = int(js_to_number(args[0]))
        
        self.dt = js_date_normalize(y, m, d, h, mi, s, ms)
        return self.dt.timestamp() * 1000.0

    def set_hours(self, *args):
        if not args:
            return self.dt.timestamp() * 1000.0
        y = self.dt.year
        m = self.dt.month - 1
        d = self.dt.day
        h = self.dt.hour
        mi = self.dt.minute
        s = self.dt.second
        ms = self.dt.microsecond // 1000
        
        h = int(js_to_number(args[0]))
        if len(args) > 1:
            mi = int(js_to_number(args[1]))
        if len(args) > 2:
            s = int(js_to_number(args[2]))
        if len(args) > 3:
            ms = int(js_to_number(args[3]))
            
        self.dt = js_date_normalize(y, m, d, h, mi, s, ms)
        return self.dt.timestamp() * 1000.0

    def set_minutes(self, *args):
        if not args:
            return self.dt.timestamp() * 1000.0
        y = self.dt.year
        m = self.dt.month - 1
        d = self.dt.day
        h = self.dt.hour
        mi = self.dt.minute
        s = self.dt.second
        ms = self.dt.microsecond // 1000
        
        mi = int(js_to_number(args[0]))
        if len(args) > 1:
            s = int(js_to_number(args[1]))
        if len(args) > 2:
            ms = int(js_to_number(args[2]))
            
        self.dt = js_date_normalize(y, m, d, h, mi, s, ms)
        return self.dt.timestamp() * 1000.0

    def set_seconds(self, *args):
        if not args:
            return self.dt.timestamp() * 1000.0
        y = self.dt.year
        m = self.dt.month - 1
        d = self.dt.day
        h = self.dt.hour
        mi = self.dt.minute
        s = self.dt.second
        ms = self.dt.microsecond // 1000
        
        s = int(js_to_number(args[0]))
        if len(args) > 1:
            ms = int(js_to_number(args[1]))
            
        self.dt = js_date_normalize(y, m, d, h, mi, s, ms)
        return self.dt.timestamp() * 1000.0

    def set_milliseconds(self, *args):
        if not args:
            return self.dt.timestamp() * 1000.0
        y = self.dt.year
        m = self.dt.month - 1
        d = self.dt.day
        h = self.dt.hour
        mi = self.dt.minute
        s = self.dt.second
        ms = self.dt.microsecond // 1000
        
        ms = int(js_to_number(args[0]))
        
        self.dt = js_date_normalize(y, m, d, h, mi, s, ms)
        return self.dt.timestamp() * 1000.0

    def __str__(self):
        return self.dt.strftime('%a %b %d %Y %H:%M:%S GMT')

    def __repr__(self):
        return self.__str__()


def js_same_value_zero(a, b):
    if isinstance(a, float) and math.isnan(a) and isinstance(b, float) and math.isnan(b):
        return True
    is_a_num = isinstance(a, (int, float)) and not isinstance(a, bool)
    is_b_num = isinstance(b, (int, float)) and not isinstance(b, bool)
    if is_a_num and is_b_num:
        return a == b
    if type(a) != type(b):
        return False
    if isinstance(a, JSObject):
        return a is b
    return a == b


# JS Set Object
class JSSet(JSObject):
    def __init__(self, iterable=None, interpreter=None):
        super().__init__()
        self.set_data = [] # list of unique values
        if iterable is not None and iterable is not UNDEFINED:
            if isinstance(iterable, JSArray):
                for x in iterable.elements:
                    self._add_val(x)
            elif isinstance(iterable, JSSet):
                for x in iterable.set_data:
                    self._add_val(x)
            elif isinstance(iterable, str):
                for x in iterable:
                    self._add_val(x)
        self._init_methods()

    def _add_val(self, val):
        if not self.has_val(val):
            self.set_data.append(val)

    def _init_methods(self):
        self.set_prop('add', JSBuiltinFunction(lambda val, *args, **kwargs: self.add(val), 'add'))
        self.set_prop('has', JSBuiltinFunction(lambda val, *args, **kwargs: self.has(val), 'has'))
        self.set_prop('delete', JSBuiltinFunction(lambda val, *args, **kwargs: self.delete_method(val), 'delete'))
        self.set_prop('clear', JSBuiltinFunction(lambda *args, **kwargs: self.clear(), 'clear'))
        self.set_prop('forEach', JSBuiltinFunction(lambda callback, this_arg=UNDEFINED, *args, **kwargs: self.forEach(callback, this_arg, kwargs.get('interpreter')), 'forEach'))
        self.set_prop('keys', JSBuiltinFunction(lambda *args, **kwargs: JSArray(list(self.set_data)), 'keys'))
        self.set_prop('values', JSBuiltinFunction(lambda *args, **kwargs: JSArray(list(self.set_data)), 'values'))
        self.set_prop('entries', JSBuiltinFunction(lambda *args, **kwargs: JSArray([JSArray([x, x]) for x in self.set_data]), 'entries'))

    def get_prop(self, key):
        if key == 'size':
            return len(self.set_data)
        return super().get_prop(key)

    def add(self, val):
        self._add_val(val)
        return self

    def has_val(self, val):
        for x in self.set_data:
            if js_same_value_zero(x, val):
                return True
        return False

    def has(self, val):
        return self.has_val(val)

    def delete_method(self, val):
        for idx, x in enumerate(self.set_data):
            if js_same_value_zero(x, val):
                self.set_data.pop(idx)
                return True
        return False

    def clear(self):
        self.set_data.clear()

    def forEach(self, callback, this_arg=UNDEFINED, interpreter=None):
        for x in list(self.set_data):
            interpreter.call_function(callback, [x, x, self], this_val=this_arg)

    def __str__(self):
        return "[object Set]"

    def __repr__(self):
        return f"JSSet({self.set_data})"


# JS Map Object
class JSMap(JSObject):
    def __init__(self, iterable=None, interpreter=None):
        super().__init__()
        self.map_data = [] # list of [key, value]
        if iterable is not None and iterable is not UNDEFINED:
            if isinstance(iterable, JSArray):
                for item in iterable.elements:
                    if isinstance(item, JSArray) and len(item.elements) >= 2:
                        self.set_val(item.elements[0], item.elements[1])
            elif isinstance(iterable, JSMap):
                for k, v in iterable.map_data:
                    self.set_val(k, v)
        self._init_methods()

    def _init_methods(self):
        self.set_prop('set', JSBuiltinFunction(lambda key, val, *args, **kwargs: self.set_val(key, val), 'set'))
        self.set_prop('get', JSBuiltinFunction(lambda key, *args, **kwargs: self.get_val(key), 'get'))
        self.set_prop('has', JSBuiltinFunction(lambda key, *args, **kwargs: self.has_val(key), 'has'))
        self.set_prop('delete', JSBuiltinFunction(lambda key, *args, **kwargs: self.delete_val(key), 'delete'))
        self.set_prop('clear', JSBuiltinFunction(lambda *args, **kwargs: self.clear_val(), 'clear'))
        self.set_prop('keys', JSBuiltinFunction(lambda *args, **kwargs: JSArray([k for k, v in self.map_data]), 'keys'))
        self.set_prop('values', JSBuiltinFunction(lambda *args, **kwargs: JSArray([v for k, v in self.map_data]), 'values'))
        self.set_prop('entries', JSBuiltinFunction(lambda *args, **kwargs: JSArray([JSArray([k, v]) for k, v in self.map_data]), 'entries'))
        self.set_prop('forEach', JSBuiltinFunction(lambda callback, this_arg=UNDEFINED, *args, **kwargs: self.forEach(callback, this_arg, kwargs.get('interpreter')), 'forEach'))

    def get_prop(self, key):
        if key == 'size':
            return len(self.map_data)
        return super().get_prop(key)

    def _find_index(self, key):
        for idx, (k, v) in enumerate(self.map_data):
            if js_same_value_zero(k, key):
                return idx
        return -1

    def set_val(self, key, val):
        idx = self._find_index(key)
        if idx != -1:
            self.map_data[idx][1] = val
        else:
            self.map_data.append([key, val])
        return self

    def get_val(self, key):
        idx = self._find_index(key)
        if idx != -1:
            return self.map_data[idx][1]
        return UNDEFINED

    def has_val(self, key):
        return self._find_index(key) != -1

    def delete_val(self, key):
        idx = self._find_index(key)
        if idx != -1:
            self.map_data.pop(idx)
            return True
        return False

    def clear_val(self):
        self.map_data.clear()

    def forEach(self, callback, this_arg=UNDEFINED, interpreter=None):
        for k, v in list(self.map_data):
            interpreter.call_function(callback, [v, k, self], this_val=this_arg)

    def __str__(self):
        return "[object Map]"

    def __repr__(self):
        return f"JSMap({self.map_data})"


# JS WeakMap Object
class JSWeakMap(JSObject):
    def __init__(self, iterable=None, interpreter=None):
        super().__init__()
        self.map_data = [] # list of [key, value]
        if iterable is not None and iterable is not UNDEFINED:
            if isinstance(iterable, JSArray):
                for item in iterable.elements:
                    if isinstance(item, JSArray) and len(item.elements) >= 2:
                        self.set_val(item.elements[0], item.elements[1])
        self._init_methods()

    def _init_methods(self):
        self.set_prop('set', JSBuiltinFunction(lambda key, val, *args, **kwargs: self.set_val(key, val), 'set'))
        self.set_prop('get', JSBuiltinFunction(lambda key, *args, **kwargs: self.get_val(key), 'get'))
        self.set_prop('has', JSBuiltinFunction(lambda key, *args, **kwargs: self.has_val(key), 'has'))
        self.set_prop('delete', JSBuiltinFunction(lambda key, *args, **kwargs: self.delete_val(key), 'delete'))

    def _find_index(self, key):
        for idx, (k, v) in enumerate(self.map_data):
            if k is key:
                return idx
        return -1

    def set_val(self, key, val):
        if not isinstance(key, JSObject):
            raise TypeError("Invalid value used as weak map key")
        idx = self._find_index(key)
        if idx != -1:
            self.map_data[idx][1] = val
        else:
            self.map_data.append([key, val])
        return self

    def get_val(self, key):
        if not isinstance(key, JSObject):
            return UNDEFINED
        idx = self._find_index(key)
        if idx != -1:
            return self.map_data[idx][1]
        return UNDEFINED

    def has_val(self, key):
        if not isinstance(key, JSObject):
            return False
        return self._find_index(key) != -1

    def delete_val(self, key):
        if not isinstance(key, JSObject):
            return False
        idx = self._find_index(key)
        if idx != -1:
            self.map_data.pop(idx)
            return True
        return False

    def __str__(self):
        return "[object WeakMap]"

    def __repr__(self):
        return "JSWeakMap()"


# JS WeakSet Object
class JSWeakSet(JSObject):
    def __init__(self, iterable=None, interpreter=None):
        super().__init__()
        self.set_data = [] # list of objects
        if iterable is not None and iterable is not UNDEFINED:
            if isinstance(iterable, JSArray):
                for item in iterable.elements:
                    self.add(item)
        self._init_methods()

    def _init_methods(self):
        self.set_prop('add', JSBuiltinFunction(lambda val, *args, **kwargs: self.add(val), 'add'))
        self.set_prop('has', JSBuiltinFunction(lambda val, *args, **kwargs: self.has(val), 'has'))
        self.set_prop('delete', JSBuiltinFunction(lambda val, *args, **kwargs: self.delete_method(val), 'delete'))

    def add(self, val):
        if not isinstance(val, JSObject):
            raise TypeError("Invalid value used in weak set")
        if val not in self.set_data:
            self.set_data.append(val)
        return self

    def has(self, val):
        if not isinstance(val, JSObject):
            return False
        return val in self.set_data

    def delete_method(self, val):
        if not isinstance(val, JSObject):
            return False
        if val in self.set_data:
            self.set_data.remove(val)
            return True
        return False

    def __str__(self):
        return "[object WeakSet]"

    def __repr__(self):
        return "JSWeakSet()"


# Retrieve member property or method from objects & primitives
def get_member_value(obj, key, interpreter=None):
    if obj is UNDEFINED:
        raise TypeError("Cannot read properties of undefined")
    if obj is NULL or obj is None:
        raise TypeError("Cannot read properties of null")

    if isinstance(obj, JSObject):
        return obj.get_prop(key)

    # String Prototype Methods
    if isinstance(obj, str):
        if key == 'length':
            return len(obj)
        if isinstance(key, int):
            if 0 <= key < len(obj): return obj[key]
            return UNDEFINED
        if isinstance(key, str) and key.isdigit():
            idx = int(key)
            if 0 <= idx < len(obj): return obj[idx]
            return UNDEFINED

        # Look in String.prototype
        if CURRENT_INTERPRETER:
            str_class = CURRENT_INTERPRETER.global_env.bindings.get('String')
            if str_class:
                proto = str_class.get_prop('prototype')
                if proto:
                    method = proto.get_prop(key)
                    if method is not UNDEFINED:
                        return method

    # Number Prototype Methods
    if isinstance(obj, (int, float)) and not isinstance(obj, bool):
        if key == 'toString':
            return JSBuiltinFunction(lambda *args, **kwargs: js_to_string(kwargs.get('this_val')), 'toString')

    return UNDEFINED


def js_array_constructor(*args):
    if len(args) == 1 and isinstance(args[0], (int, float)):
        length = int(args[0])
        return JSArray([UNDEFINED] * length)
    return JSArray(args)


# JS String Method Helper Functions
def js_string_split(s, sep):
    if sep is UNDEFINED:
        return JSArray([s])
    sep_str = js_to_string(sep)
    if sep_str == "":
        return JSArray(list(s))
    return JSArray(s.split(sep_str))

def js_string_replace(s, pat, rep):
    return s.replace(js_to_string(pat), js_to_string(rep), 1)

def js_string_replace_all(s, pat, rep):
    return s.replace(js_to_string(pat), js_to_string(rep))

def js_string_substring(s, start, end=UNDEFINED):
    length = len(s)
    st = int(js_to_number(start))
    st = max(0, min(st, length))
    
    if end is UNDEFINED:
        en = length
    else:
        en = int(js_to_number(end))
        en = max(0, min(en, length))
        
    if st > en:
        st, en = en, st
    return s[st:en]

def js_string_slice(s, start, end=UNDEFINED):
    length = len(s)
    st = int(js_to_number(start))
    if st < 0: st = max(length + st, 0)
    else: st = min(st, length)
    
    if end is UNDEFINED:
        en = length
    else:
        en = int(js_to_number(end))
        if en < 0: en = max(length + en, 0)
        else: en = min(en, length)
        
    if st >= en: return ""
    return s[st:en]

def js_string_includes(s, search_str, pos=0):
    p = int(js_to_number(pos))
    p = max(0, min(p, len(s)))
    return js_to_string(search_str) in s[p:]

def js_string_starts_with(s, search_str, pos=0):
    p = int(js_to_number(pos))
    p = max(0, min(p, len(s)))
    return s.startswith(js_to_string(search_str), p)

def js_string_ends_with(s, search_str, length=UNDEFINED):
    en = len(s) if length is UNDEFINED else int(js_to_number(length))
    en = max(0, min(en, len(s)))
    return s[:en].endswith(js_to_string(search_str))

def js_string_index_of(s, search_str, pos=0):
    p = int(js_to_number(pos))
    p = max(0, min(p, len(s)))
    return s.find(js_to_string(search_str), p)


# Helper formatting for console.log
def js_format_val(val, depth=0):
    if val is UNDEFINED:
        return "undefined"
    if val is NULL or val is None:
        return "null"
    if val is True:
        return "true"
    if val is False:
        return "false"
    if isinstance(val, str):
        return f"'{val}'" if depth > 0 else val
    if isinstance(val, (int, float)):
        import math
        if math.isnan(val): return "NaN"
        if val == float('inf'): return "Infinity"
        if val == float('-inf'): return "-Infinity"
        if isinstance(val, float) and val.is_integer():
            return str(int(val))
        return str(val)
    if isinstance(val, JSArray):
        elements_str = ", ".join(js_format_val(x, depth + 1) for x in val.elements)
        return f"[ {elements_str} ]" if val.elements else "[]"
    if isinstance(val, JSDate):
        return str(val)
    if isinstance(val, JSSet):
        elements_str = ", ".join(js_format_val(x, depth + 1) for x in val.set_data.keys())
        return f"Set({len(val.set_data)}) {{ {elements_str} }}" if val.set_data else "Set(0) {}"
    if isinstance(val, JSFunction) or isinstance(val, JSBuiltinFunction):
        return str(val)
    if isinstance(val, JSObject):
        props = []
        for k, v in val.properties.items():
            props.append(f"{k}: {js_format_val(v, depth + 1)}")
        props_str = ", ".join(props)
        return f"{{ {props_str} }}" if val.properties else "{}"
    return str(val)


# Exceptions for control flow
class ReturnException(Exception):
    def __init__(self, value):
        self.value = value

class BreakException(Exception):
    pass

class ContinueException(Exception):
    pass


# JS Function class (User-defined & Closures)
class JSFunction(JSObject):
    def __init__(self, node, env, name=None):
        super().__init__()
        self.node = node
        self.env = env
        self.name = name

    def __str__(self):
        name_str = f" {self.name}" if self.name else ""
        return f"function{name_str}() {{ [code] }}"

    def __repr__(self):
        return self.__str__()


# Custom JS Interpreter class
class JSInterpreter:
    def __init__(self):
        self.global_env = Environment()
        self._init_globals()

    def _init_globals(self):
        # Object constructor and prototype
        object_prototype = JSObject()
        object_constructor = JSBuiltinFunction(lambda *args, **kwargs: JSObject(), 'Object')
        object_constructor.set_prop('prototype', object_prototype)
        
        def js_object_keys(obj, *args, **kwargs):
            if obj is UNDEFINED or obj is NULL or obj is None:
                raise TypeError("Cannot convert undefined or null to object")
            if isinstance(obj, JSObject):
                return JSArray([k for k in obj.properties.keys() if not isinstance(k, JSSymbol)])
            return JSArray([])
            
        def js_object_values(obj, *args, **kwargs):
            if obj is UNDEFINED or obj is NULL or obj is None:
                raise TypeError("Cannot convert undefined or null to object")
            if isinstance(obj, JSObject):
                return JSArray([v for k, v in obj.properties.items() if not isinstance(k, JSSymbol)])
            return JSArray([])
            
        def js_object_entries(obj, *args, **kwargs):
            if obj is UNDEFINED or obj is NULL or obj is None:
                raise TypeError("Cannot convert undefined or null to object")
            if isinstance(obj, JSObject):
                return JSArray([JSArray([k, v]) for k, v in obj.properties.items() if not isinstance(k, JSSymbol)])
            return JSArray([])
            
        def js_object_assign(target, *sources, **kwargs):
            if target is UNDEFINED or target is NULL or target is None:
                raise TypeError("Cannot convert undefined or null to object")
            for source in sources:
                if source is not UNDEFINED and source is not NULL and source is not None:
                    if isinstance(source, JSObject):
                        for k, v in source.properties.items():
                            target.set_prop(k, v)
            return target
            
        def js_object_get_own_property_symbols(obj, *args, **kwargs):
            if obj is UNDEFINED or obj is NULL or obj is None:
                raise TypeError("Cannot convert undefined or null to object")
            if isinstance(obj, JSObject):
                return JSArray([k for k in obj.properties.keys() if isinstance(k, JSSymbol)])
            return JSArray([])

        object_constructor.set_prop('keys', JSBuiltinFunction(js_object_keys, 'keys'))
        object_constructor.set_prop('values', JSBuiltinFunction(js_object_values, 'values'))
        object_constructor.set_prop('entries', JSBuiltinFunction(js_object_entries, 'entries'))
        object_constructor.set_prop('assign', JSBuiltinFunction(js_object_assign, 'assign'))
        object_constructor.set_prop('getOwnPropertySymbols', JSBuiltinFunction(js_object_get_own_property_symbols, 'getOwnPropertySymbols'))
        
        self.global_env.define('Object', object_constructor)

        # Array constructor and prototype
        array_prototype = JSObject()
        array_constructor = JSBuiltinFunction(lambda *args, **kwargs: js_array_constructor(*args), 'Array')
        array_constructor.set_prop('prototype', array_prototype)
        self.global_env.define('Array', array_constructor)

        # Define methods on Array.prototype
        array_prototype.set_prop('push', JSBuiltinFunction(lambda *args, **kwargs: kwargs.get('this_val').push(*args), 'push'))
        array_prototype.set_prop('pop', JSBuiltinFunction(lambda *args, **kwargs: kwargs.get('this_val').pop(), 'pop'))
        array_prototype.set_prop('shift', JSBuiltinFunction(lambda *args, **kwargs: kwargs.get('this_val').shift(), 'shift'))
        array_prototype.set_prop('unshift', JSBuiltinFunction(lambda *args, **kwargs: kwargs.get('this_val').unshift(*args), 'unshift'))
        array_prototype.set_prop('slice', JSBuiltinFunction(lambda *args, **kwargs: kwargs.get('this_val').slice_method(*args), 'slice'))
        array_prototype.set_prop('splice', JSBuiltinFunction(lambda *args, **kwargs: kwargs.get('this_val').splice_method(*args), 'splice'))
        array_prototype.set_prop('concat', JSBuiltinFunction(lambda *args, **kwargs: kwargs.get('this_val').concat(*args), 'concat'))
        array_prototype.set_prop('includes', JSBuiltinFunction(lambda *args, **kwargs: kwargs.get('this_val').includes(*args), 'includes'))
        array_prototype.set_prop('indexOf', JSBuiltinFunction(lambda *args, **kwargs: kwargs.get('this_val').indexOf(*args), 'indexOf'))
        array_prototype.set_prop('lastIndexOf', JSBuiltinFunction(lambda *args, **kwargs: kwargs.get('this_val').lastIndexOf(*args), 'lastIndexOf'))
        array_prototype.set_prop('flat', JSBuiltinFunction(lambda *args, **kwargs: kwargs.get('this_val').flat(*args), 'flat'))
        array_prototype.set_prop('reverse', JSBuiltinFunction(lambda *args, **kwargs: kwargs.get('this_val').reverse(), 'reverse'))
        array_prototype.set_prop('join', JSBuiltinFunction(lambda *args, **kwargs: kwargs.get('this_val').join(*args), 'join'))
        array_prototype.set_prop('sort', JSBuiltinFunction(lambda *args, **kwargs: kwargs.get('this_val').sort_method(*args, interpreter=kwargs.get('interpreter')), 'sort'))
        array_prototype.set_prop('map', JSBuiltinFunction(lambda *args, **kwargs: kwargs.get('this_val').map_method(*args, interpreter=kwargs.get('interpreter')), 'map'))
        array_prototype.set_prop('filter', JSBuiltinFunction(lambda *args, **kwargs: kwargs.get('this_val').filter_method(*args, interpreter=kwargs.get('interpreter')), 'filter'))
        array_prototype.set_prop('reduce', JSBuiltinFunction(lambda *args, **kwargs: kwargs.get('this_val').reduce_method(*args, interpreter=kwargs.get('interpreter')), 'reduce'))
        array_prototype.set_prop('find', JSBuiltinFunction(lambda *args, **kwargs: kwargs.get('this_val').find_method(*args, interpreter=kwargs.get('interpreter')), 'find'))
        array_prototype.set_prop('some', JSBuiltinFunction(lambda *args, **kwargs: kwargs.get('this_val').some_method(*args, interpreter=kwargs.get('interpreter')), 'some'))
        array_prototype.set_prop('every', JSBuiltinFunction(lambda *args, **kwargs: kwargs.get('this_val').every_method(*args, interpreter=kwargs.get('interpreter')), 'every'))
        array_prototype.set_prop('forEach', JSBuiltinFunction(lambda *args, **kwargs: kwargs.get('this_val').forEach_method(*args, interpreter=kwargs.get('interpreter')), 'forEach'))

        # String constructor and prototype
        string_prototype = JSObject()
        string_constructor = JSBuiltinFunction(lambda val="", *args, **kwargs: js_to_string(val), 'String')
        string_constructor.set_prop('prototype', string_prototype)
        # Static fromCharCode
        string_constructor.set_prop('fromCharCode', JSBuiltinFunction(lambda *args, **kwargs: "".join(chr(int(js_to_number(c))) for c in args), 'fromCharCode'))
        self.global_env.define('String', string_constructor)

        # Define methods on String.prototype
        string_prototype.set_prop('split', JSBuiltinFunction(lambda *args, **kwargs: js_string_split(kwargs.get('this_val'), *args), 'split'))
        string_prototype.set_prop('replace', JSBuiltinFunction(lambda *args, **kwargs: js_string_replace(kwargs.get('this_val'), *args), 'replace'))
        string_prototype.set_prop('replaceAll', JSBuiltinFunction(lambda *args, **kwargs: js_string_replace_all(kwargs.get('this_val'), *args), 'replaceAll'))
        string_prototype.set_prop('substring', JSBuiltinFunction(lambda *args, **kwargs: js_string_substring(kwargs.get('this_val'), *args), 'substring'))
        string_prototype.set_prop('slice', JSBuiltinFunction(lambda *args, **kwargs: js_string_slice(kwargs.get('this_val'), *args), 'slice'))
        string_prototype.set_prop('trim', JSBuiltinFunction(lambda *args, **kwargs: kwargs.get('this_val').strip(), 'trim'))
        string_prototype.set_prop('toUpperCase', JSBuiltinFunction(lambda *args, **kwargs: kwargs.get('this_val').upper(), 'toUpperCase'))
        string_prototype.set_prop('toLowerCase', JSBuiltinFunction(lambda *args, **kwargs: kwargs.get('this_val').lower(), 'toLowerCase'))
        string_prototype.set_prop('includes', JSBuiltinFunction(lambda *args, **kwargs: js_string_includes(kwargs.get('this_val'), *args), 'includes'))
        string_prototype.set_prop('startsWith', JSBuiltinFunction(lambda *args, **kwargs: js_string_starts_with(kwargs.get('this_val'), *args), 'startsWith'))
        string_prototype.set_prop('endsWith', JSBuiltinFunction(lambda *args, **kwargs: js_string_ends_with(kwargs.get('this_val'), *args), 'endsWith'))
        string_prototype.set_prop('indexOf', JSBuiltinFunction(lambda *args, **kwargs: js_string_index_of(kwargs.get('this_val'), *args), 'indexOf'))

        # console
        console = JSObject()
        console.set_prop('log', JSBuiltinFunction(self._js_console_log, 'log'))
        self.global_env.define('console', console)

        # Math
        math_obj = JSObject()
        math_obj.set_prop('floor', JSBuiltinFunction(lambda x, *args, **kwargs: math.floor(js_to_number(x)), 'floor'))
        math_obj.set_prop('random', JSBuiltinFunction(lambda *args, **kwargs: random.random(), 'random'))
        math_obj.set_prop('round', JSBuiltinFunction(lambda x, *args, **kwargs: js_math_round(x), 'round'))
        math_obj.set_prop('ceil', JSBuiltinFunction(lambda x, *args, **kwargs: math.ceil(js_to_number(x)), 'ceil'))
        math_obj.set_prop('abs', JSBuiltinFunction(lambda x, *args, **kwargs: abs(js_to_number(x)), 'abs'))
        math_obj.set_prop('max', JSBuiltinFunction(lambda *args, **kwargs: max(js_to_number(arg) for arg in args) if args else float('-inf'), 'max'))
        math_obj.set_prop('min', JSBuiltinFunction(lambda *args, **kwargs: min(js_to_number(arg) for arg in args) if args else float('inf'), 'min'))
        math_obj.set_prop('pow', JSBuiltinFunction(lambda x, y, *args, **kwargs: js_to_number(x) ** js_to_number(y), 'pow'))
        math_obj.set_prop('sqrt', JSBuiltinFunction(lambda x, *args, **kwargs: math.sqrt(js_to_number(x)), 'sqrt'))
        math_obj.set_prop('PI', math.pi)
        math_obj.set_prop('E', math.e)
        self.global_env.define('Math', math_obj)

        # Date
        date_constructor = JSBuiltinFunction(self._js_date_constructor, 'Date')
        date_constructor.set_prop('now', JSBuiltinFunction(lambda *args, **kwargs: datetime.now().timestamp() * 1000.0, 'now'))
        self.global_env.define('Date', date_constructor)

        # parseInt / parseFloat
        self.global_env.define('parseInt', JSBuiltinFunction(lambda x, radix=10, *args, **kwargs: self._js_parse_int(x, radix), 'parseInt'))
        self.global_env.define('parseFloat', JSBuiltinFunction(lambda x, *args, **kwargs: self._js_parse_float(x), 'parseFloat'))

        # Global properties
        self.global_env.define('undefined', UNDEFINED)
        self.global_env.define('NaN', float('nan'))
        self.global_env.define('Infinity', float('inf'))

        # DOM / Browser environment stubs
        document = JSObject()
        document.set_prop('getElementById', JSBuiltinFunction(lambda *args, **kwargs: DOMStub("element"), 'getElementById'))
        document.set_prop('createElement', JSBuiltinFunction(lambda *args, **kwargs: DOMStub("element"), 'createElement'))
        document.set_prop('body', DOMStub("body"))
        self.global_env.define('document', document)

        window = JSObject()
        window.set_prop('document', document)
        self.global_env.define('window', window)
        self.global_env.define('this', window)

        # Set, Map, WeakMap, WeakSet, isNaN, isFinite
        def js_set_constructor(iterable=None, *args, **kwargs):
            is_new = kwargs.get('is_constructor', False)
            if not is_new:
                raise TypeError("Constructor Set requires 'new'")
            return JSSet(iterable, interpreter=kwargs.get('interpreter'))
        self.global_env.define('Set', JSBuiltinFunction(js_set_constructor, 'Set'))

        def js_map_constructor(iterable=None, *args, **kwargs):
            is_new = kwargs.get('is_constructor', False)
            if not is_new:
                raise TypeError("Constructor Map requires 'new'")
            return JSMap(iterable, interpreter=kwargs.get('interpreter'))
        self.global_env.define('Map', JSBuiltinFunction(js_map_constructor, 'Map'))

        def js_weakmap_constructor(iterable=None, *args, **kwargs):
            is_new = kwargs.get('is_constructor', False)
            if not is_new:
                raise TypeError("Constructor WeakMap requires 'new'")
            return JSWeakMap(iterable, interpreter=kwargs.get('interpreter'))
        self.global_env.define('WeakMap', JSBuiltinFunction(js_weakmap_constructor, 'WeakMap'))

        def js_weakset_constructor(iterable=None, *args, **kwargs):
            is_new = kwargs.get('is_constructor', False)
            if not is_new:
                raise TypeError("Constructor WeakSet requires 'new'")
            return JSWeakSet(iterable, interpreter=kwargs.get('interpreter'))
        self.global_env.define('WeakSet', JSBuiltinFunction(js_weakset_constructor, 'WeakSet'))
        self.global_env.define('isNaN', JSBuiltinFunction(lambda x, *args, **kwargs: math.isnan(js_to_number(x)), 'isNaN'))
        self.global_env.define('isFinite', JSBuiltinFunction(lambda x, *args, **kwargs: not math.isnan(js_to_number(x)) and not math.isinf(js_to_number(x)), 'isFinite'))

        # Symbol constructor
        def js_symbol_constructor(description="", *args, **kwargs):
            desc = "" if description is UNDEFINED else js_to_string(description)
            return JSSymbol(desc)
        self.global_env.define('Symbol', JSBuiltinFunction(js_symbol_constructor, 'Symbol'))

        # structuredClone
        def js_structured_clone(val, *args, **kwargs):
            def clone_val(v, memo=None):
                if memo is None:
                    memo = {}
                if id(v) in memo:
                    return memo[id(v)]
                if v is UNDEFINED or v is NULL or v is None:
                    return v
                if isinstance(v, (int, float, str, bool)):
                    return v
                if isinstance(v, (JSFunction, JSBuiltinFunction)):
                    raise RuntimeError("DataCloneError: Cannot clone function")
                if isinstance(v, JSDate):
                    res = JSDate(v.dt)
                    memo[id(v)] = res
                    return res
                if isinstance(v, JSSet):
                    res = JSSet(v.set_data, interpreter=kwargs.get('interpreter'))
                    memo[id(v)] = res
                    return res
                if isinstance(v, JSMap):
                    res = JSMap(v, interpreter=kwargs.get('interpreter'))
                    memo[id(v)] = res
                    return res
                if isinstance(v, JSArray):
                    res = JSArray()
                    memo[id(v)] = res
                    res.elements = [clone_val(x, memo) for x in v.elements]
                    return res
                if isinstance(v, JSObject):
                    if isinstance(v, DOMStub):
                        raise RuntimeError("DataCloneError: Cannot clone DOM node")
                    res = JSObject()
                    memo[id(v)] = res
                    for k, val_prop in v.properties.items():
                        res.set_prop(k, clone_val(val_prop, memo))
                    return res
                return v
            return clone_val(val)
        self.global_env.define('structuredClone', JSBuiltinFunction(js_structured_clone, 'structuredClone'))

    def _js_console_log(self, *args, **kwargs):
        output = " ".join(js_format_val(arg) for arg in args)
        print(output)
        return UNDEFINED

    def _js_date_constructor(self, *args, **kwargs):
        is_new = kwargs.get('is_constructor', False)
        if not is_new:
            return datetime.now().strftime('%a %b %d %Y %H:%M:%S GMT')

        if len(args) == 0:
            return JSDate()
        elif len(args) == 1:
            arg = args[0]
            if isinstance(arg, JSDate):
                return JSDate(arg.dt)
            elif isinstance(arg, (int, float)):
                try:
                    epoch_local = datetime.fromtimestamp(0)
                except Exception:
                    epoch_local = datetime(1970, 1, 1)
                return JSDate(epoch_local + timedelta(milliseconds=arg))
            else:
                date_str = js_to_string(arg)
                try:
                    parsed_dt = datetime.fromisoformat(date_str.replace('Z', '+00:00'))
                    if parsed_dt.tzinfo is not None:
                        parsed_dt = parsed_dt.astimezone().replace(tzinfo=None)
                    return JSDate(parsed_dt)
                except ValueError:
                    for fmt in ('%Y-%m-%d', '%Y/%m/%d', '%a %b %d %Y %H:%M:%S GMT'):
                        try:
                            return JSDate(datetime.strptime(date_str, fmt))
                        except ValueError:
                            pass
                    return JSDate()
        else:
            y = int(js_to_number(args[0]))
            m = int(js_to_number(args[1]))
            
            if 0 <= y <= 99:
                y += 1900
                
            d = int(js_to_number(args[2])) if len(args) > 2 else 1
            h = int(js_to_number(args[3])) if len(args) > 3 else 0
            mi = int(js_to_number(args[4])) if len(args) > 4 else 0
            s = int(js_to_number(args[5])) if len(args) > 5 else 0
            ms = int(js_to_number(args[6])) if len(args) > 6 else 0
            return JSDate(js_date_normalize(y, m, d, h, mi, s, ms))

    def _js_parse_int(self, x, radix=10):
        s = js_to_string(x).strip()
        if not s:
            return float('nan')
        
        sign = 1
        if s[0] == '-':
            sign = -1
            s = s[1:]
        elif s[0] == '+':
            s = s[1:]
            
        rad = int(js_to_number(radix)) if radix is not UNDEFINED and radix is not None else 10
        if rad == 0:
            rad = 10
            
        if rad == 16 and s.lower().startswith('0x'):
            s = s[2:]
        elif rad == 10 and s.lower().startswith('0x'):
            rad = 16
            s = s[2:]
            
        digits = []
        valid_chars = "0123456789abcdefghijklmnopqrstuvwxyz"[:rad]
        for c in s.lower():
            if c in valid_chars:
                digits.append(c)
            else:
                break
                
        if not digits:
            return float('nan')
            
        try:
            return sign * int("".join(digits), rad)
        except ValueError:
            return float('nan')

    def _js_parse_float(self, x):
        s = js_to_string(x).strip()
        m = re.match(r'^[-+]?[0-9]*\.?[0-9]+([eE][-+]?[0-9]+)?', s)
        if not m:
            return float('nan')
        try:
            return float(m.group(0))
        except ValueError:
            return float('nan')

    def assign_pattern(self, pattern, val, env, kind='let', is_const=False):
        if pattern.type == 'ObjectPattern':
            if val is UNDEFINED or val is NULL or val is None:
                raise TypeError("Cannot destructure undefined or null")
            for prop in pattern.properties:
                if prop.key.type == 'Identifier':
                    key_name = prop.key.name
                else:
                    key_name = js_to_string(prop.key.value)
                
                prop_val = get_member_value(val, key_name, self)
                
                target = prop.value
                if target.type == 'AssignmentPattern':
                    default_node = target.right
                    target = target.left
                    if prop_val is UNDEFINED:
                        prop_val = self.evaluate(default_node, env)
                
                if target.type == 'Identifier':
                    name = target.name
                    if kind == 'var':
                        env.define_var(name, prop_val)
                    elif kind == 'let' or kind == 'const':
                        env.define(name, prop_val, is_const=is_const)
                    elif kind == 'assign':
                        env.assign(name, prop_val)
                else:
                    self.assign_pattern(target, prop_val, env, kind=kind, is_const=is_const)
                    
        elif pattern.type == 'ArrayPattern':
            if val is UNDEFINED or val is NULL or val is None:
                raise TypeError("Cannot destructure undefined or null")
            items = []
            if isinstance(val, JSArray):
                items = val.elements
            elif isinstance(val, JSSet):
                items = val.set_data
            elif isinstance(val, JSMap):
                items = [JSArray([k, v]) for k, v in val.map_data]
            elif isinstance(val, str):
                items = list(val)
            else:
                raise TypeError("Target is not iterable")
                
            for i, elem in enumerate(pattern.elements):
                if elem is None:
                    continue
                
                if elem.type == 'RestElement':
                    rest_val = JSArray(items[i:])
                    target = elem.argument
                    if target.type == 'Identifier':
                        name = target.name
                        if kind == 'var':
                            env.define_var(name, rest_val)
                        elif kind == 'let' or kind == 'const':
                            env.define(name, rest_val, is_const=is_const)
                        elif kind == 'assign':
                            env.assign(name, rest_val)
                    else:
                        self.assign_pattern(target, rest_val, env, kind=kind, is_const=is_const)
                    break
                
                prop_val = items[i] if i < len(items) else UNDEFINED
                
                target = elem
                if target.type == 'AssignmentPattern':
                    default_node = target.right
                    target = target.left
                    if prop_val is UNDEFINED:
                        prop_val = self.evaluate(default_node, env)
                        
                if target.type == 'Identifier':
                    name = target.name
                    if kind == 'var':
                        env.define_var(name, prop_val)
                    elif kind == 'let' or kind == 'const':
                        env.define(name, prop_val, is_const=is_const)
                    elif kind == 'assign':
                        env.assign(name, prop_val)
                else:
                    self.assign_pattern(target, prop_val, env, kind=kind, is_const=is_const)

    def evaluate(self, node, env):
        global CURRENT_INTERPRETER
        CURRENT_INTERPRETER = self
        if node is None:
            return None

        # Literals
        if node.type == 'Literal':
            val = node.value
            if val is None:
                return NULL
            return val

        # Template Literals
        if node.type == 'TemplateLiteral':
            result = ""
            for i in range(len(node.quasis)):
                result += node.quasis[i].value.cooked
                if i < len(node.expressions):
                    result += js_to_string(self.evaluate(node.expressions[i], env))
            return result

        # Identifier
        if node.type == 'Identifier':
            env_found = env.lookup(node.name)
            if env_found is not None:
                return env_found.bindings[node.name]
            raise NameError(f"{node.name} is not defined")

        # ThisExpression
        if node.type == 'ThisExpression':
            env_found = env.lookup('this')
            if env_found is not None:
                return env_found.bindings['this']
            return UNDEFINED

        # Program / Block / Statements
        if node.type == 'Program':
            for stmt in node.body:
                self.evaluate(stmt, env)
            return None

        if node.type == 'BlockStatement':
            block_env = Environment(parent=env, is_block_scope=True)
            for stmt in node.body:
                self.evaluate(stmt, block_env)
            return None

        if node.type == 'ExpressionStatement':
            return self.evaluate(node.expression, env)

        # Declarations
        if node.type == 'VariableDeclaration':
            is_const = (node.kind == 'const')
            for decl in node.declarations:
                val = UNDEFINED
                if decl.init is not None:
                    val = self.evaluate(decl.init, env)
                
                if decl.id.type == 'Identifier':
                    name = decl.id.name
                    if node.kind == 'var':
                        env.define_var(name, val)
                    else:
                        env.define(name, val, is_const=is_const)
                else:
                    self.assign_pattern(decl.id, val, env, kind=node.kind, is_const=is_const)
            return None

        if node.type == 'FunctionDeclaration':
            name = node.id.name
            func = JSFunction(node, env, name=name)
            env.define(name, func)
            return None

        # Functions Expressions / Arrow Functions
        if node.type == 'FunctionExpression':
            name = node.id.name if node.id is not None else None
            return JSFunction(node, env, name=name)

        if node.type == 'ArrowFunctionExpression':
            return JSFunction(node, env, name=None)

        # Control Flow Statements
        if node.type == 'IfStatement':
            test_val = self.evaluate(node.test, env)
            if js_to_boolean(test_val):
                self.evaluate(node.consequent, env)
            elif node.alternate is not None:
                self.evaluate(node.alternate, env)
            return None

        if node.type == 'SwitchStatement':
            disc_val = self.evaluate(node.discriminant, env)
            matched = False
            fallback_case = None
            try:
                for case in node.cases:
                    if case.test is None:
                        fallback_case = case
                        continue
                    
                    if not matched:
                        case_val = self.evaluate(case.test, env)
                        if js_strict_equals(disc_val, case_val):
                            matched = True
                            
                    if matched:
                        for stmt in case.consequent:
                            self.evaluate(stmt, env)
                
                if not matched and fallback_case is not None:
                    for stmt in fallback_case.consequent:
                        self.evaluate(stmt, env)
            except BreakException:
                pass
            return None

        if node.type == 'TryStatement':
            try:
                self.evaluate(node.block, env)
            except Exception as e:
                if isinstance(e, (ReturnException, BreakException, ContinueException)):
                    raise e
                if node.handler is not None:
                    catch_env = Environment(parent=env, is_block_scope=True)
                    if node.handler.param is not None:
                        js_err = str(e)
                        catch_env.define(node.handler.param.name, js_err)
                    self.evaluate(node.handler.body, catch_env)
                else:
                    raise e
            finally:
                if node.finalizer is not None:
                    self.evaluate(node.finalizer, env)
            return None

        # Loops
        if node.type == 'ForStatement':
            loop_env = Environment(parent=env, is_block_scope=True)
            if node.init is not None:
                self.evaluate(node.init, loop_env)
                
            while True:
                if node.test is not None:
                    test_val = self.evaluate(node.test, loop_env)
                    if not js_to_boolean(test_val):
                        break
                        
                # Create scope copy for this iteration
                iter_env = Environment(parent=env, is_block_scope=True)
                for k, v in loop_env.bindings.items():
                    iter_env.define(k, v, is_const=k in loop_env.is_const)
                    
                try:
                    if node.body is not None:
                        self.evaluate(node.body, iter_env)
                except BreakException:
                    break
                except ContinueException:
                    pass
                
                # Propagate changes back
                for k in loop_env.bindings.keys():
                    if k in iter_env.bindings:
                        loop_env.bindings[k] = iter_env.bindings[k]
                        
                if node.update is not None:
                    self.evaluate(node.update, loop_env)
            return None

        if node.type == 'ForOfStatement':
            iterable = self.evaluate(node.right, env)
            items = []
            if isinstance(iterable, JSArray):
                items = iterable.elements
            elif isinstance(iterable, JSSet):
                items = iterable.set_data
            elif isinstance(iterable, JSMap):
                items = [JSArray([k, v]) for k, v in iterable.map_data]
            elif isinstance(iterable, str):
                items = list(iterable)
            else:
                raise TypeError("Spread/iteration target must be array, set, map, or string")
                
            for item in items:
                iter_env = Environment(parent=env, is_block_scope=True)
                if node.left.type == 'VariableDeclaration':
                    is_const = (node.left.kind == 'const')
                    decl = node.left.declarations[0]
                    if decl.id.type == 'Identifier':
                        iter_env.define(decl.id.name, item, is_const=is_const)
                    else:
                        self.assign_pattern(decl.id, item, iter_env, kind=node.left.kind, is_const=is_const)
                elif node.left.type == 'Identifier':
                    env.assign(node.left.name, item)
                else:
                    self.assign_pattern(node.left, item, env, kind='assign')
                    
                try:
                    self.evaluate(node.body, iter_env)
                except BreakException:
                    break
                except ContinueException:
                    pass
            return None

        if node.type == 'ForInStatement':
            obj = self.evaluate(node.right, env)
            keys = []
            if isinstance(obj, JSObject):
                keys = [k for k in obj.properties.keys() if not isinstance(k, JSSymbol)]
            if isinstance(obj, JSArray):
                keys = [str(i) for i in range(len(obj.elements))]
                
            for key in keys:
                iter_env = Environment(parent=env, is_block_scope=True)
                if node.left.type == 'VariableDeclaration':
                    is_const = (node.left.kind == 'const')
                    name = node.left.declarations[0].id.name
                    iter_env.define(name, key, is_const=is_const)
                elif node.left.type == 'Identifier':
                    env.assign(node.left.name, key)
                    
                try:
                    self.evaluate(node.body, iter_env)
                except BreakException:
                    break
                except ContinueException:
                    pass
            return None

        if node.type == 'WhileStatement':
            while True:
                test_val = self.evaluate(node.test, env)
                if not js_to_boolean(test_val):
                    break
                try:
                    self.evaluate(node.body, env)
                except BreakException:
                    break
                except ContinueException:
                    pass
            return None

        if node.type == 'DoWhileStatement':
            while True:
                try:
                    self.evaluate(node.body, env)
                except BreakException:
                    break
                except ContinueException:
                    pass
                    
                test_val = self.evaluate(node.test, env)
                if not js_to_boolean(test_val):
                    break
            return None

        if node.type == 'BreakStatement':
            raise BreakException()

        if node.type == 'ContinueStatement':
            raise ContinueException()

        if node.type == 'ReturnStatement':
            val = UNDEFINED
            if node.argument is not None:
                val = self.evaluate(node.argument, env)
            raise ReturnException(val)

        # Expressions
        if node.type == 'ArrayExpression':
            elements = []
            for elem in node.elements:
                if elem.type == 'SpreadElement':
                    spread_val = self.evaluate(elem.argument, env)
                    if isinstance(spread_val, JSArray):
                        elements.extend(spread_val.elements)
                    elif isinstance(spread_val, JSSet):
                        elements.extend(spread_val.set_data)
                    elif isinstance(spread_val, JSMap):
                        elements.extend(JSArray([k, v]) for k, v in spread_val.map_data)
                    elif isinstance(spread_val, str):
                        elements.extend(list(spread_val))
                    else:
                        raise TypeError("Spread iterable must be array, set, map, or string")
                else:
                    elements.append(self.evaluate(elem, env))
            return JSArray(elements)

        if node.type == 'ObjectExpression':
            obj = JSObject()
            for prop in node.properties:
                if prop.computed:
                    key = self.evaluate(prop.key, env)
                    if not isinstance(key, JSSymbol):
                        key = js_to_string(key)
                elif prop.key.type == 'Identifier':
                    key = prop.key.name
                else:
                    key = js_to_string(prop.key.value)
                val = self.evaluate(prop.value, env)
                obj.set_prop(key, val)
            return obj

        if node.type == 'MemberExpression':
            obj = self.evaluate(node.object, env)
            if node.computed:
                key = self.evaluate(node.property, env)
            else:
                key = node.property.name
            return get_member_value(obj, key, self)

        if node.type == 'CallExpression':
            if node.callee.type == 'MemberExpression':
                obj = self.evaluate(node.callee.object, env)
                if node.callee.computed:
                    key = self.evaluate(node.callee.property, env)
                else:
                    key = node.callee.property.name
                func = get_member_value(obj, key, self)
                this_val = obj
            else:
                func = self.evaluate(node.callee, env)
                this_val = None
                
            args = []
            for arg in node.arguments:
                if arg.type == 'SpreadElement':
                    spread_val = self.evaluate(arg.argument, env)
                    if isinstance(spread_val, JSArray):
                        args.extend(spread_val.elements)
                    elif isinstance(spread_val, JSSet):
                        args.extend(spread_val.set_data)
                    elif isinstance(spread_val, JSMap):
                        args.extend(JSArray([k, v]) for k, v in spread_val.map_data)
                    elif isinstance(spread_val, str):
                        args.extend(list(spread_val))
                    else:
                        raise TypeError("Spread iterable must be array, set, map, or string")
                else:
                    args.append(self.evaluate(arg, env))
            return self.call_function(func, args, this_val=this_val)

        if node.type == 'NewExpression':
            func = self.evaluate(node.callee, env)
            args = [self.evaluate(arg, env) for arg in node.arguments]
            return self.call_function(func, args, is_constructor=True)

        if node.type == 'BinaryExpression':
            left_val = self.evaluate(node.left, env)
            right_val = self.evaluate(node.right, env)
            op = node.operator
            if op == '==': return js_loose_equals(left_val, right_val)
            if op == '!=': return not js_loose_equals(left_val, right_val)
            if op == '===': return js_strict_equals(left_val, right_val)
            if op == '!==': return not js_strict_equals(left_val, right_val)
            if op == '+': return js_add(left_val, right_val)
            if op == '-': return js_sub(left_val, right_val)
            if op == '*': return js_mul(left_val, right_val)
            if op == '/': return js_div(left_val, right_val)
            if op == '%': return js_mod(left_val, right_val)
            if op == '**': return js_pow(left_val, right_val)
            if op == '<': return js_lt(left_val, right_val)
            if op == '<=': return js_lte(left_val, right_val)
            if op == '>': return js_gt(left_val, right_val)
            if op == '>=': return js_gte(left_val, right_val)
            raise ValueError(f"Unknown binary operator: {op}")

        if node.type == 'LogicalExpression':
            left_val = self.evaluate(node.left, env)
            op = node.operator
            if op == '||':
                if js_to_boolean(left_val):
                    return left_val
                return self.evaluate(node.right, env)
            if op == '&&':
                if not js_to_boolean(left_val):
                    return left_val
                return self.evaluate(node.right, env)
            raise ValueError(f"Unknown logical operator: {op}")

        if node.type == 'UnaryExpression':
            op = node.operator
            if op == 'delete':
                if node.argument.type == 'MemberExpression':
                    obj = self.evaluate(node.argument.object, env)
                    if obj is UNDEFINED:
                        raise TypeError("Cannot read properties of undefined")
                    if obj is NULL or obj is None:
                        raise TypeError("Cannot read properties of null")
                    
                    if node.argument.computed:
                        key = self.evaluate(node.argument.property, env)
                    else:
                        key = node.argument.property.name
                    
                    if isinstance(obj, JSObject):
                        if isinstance(obj, JSArray):
                            if isinstance(key, int):
                                if 0 <= key < len(obj.elements):
                                    obj.elements[key] = UNDEFINED
                            elif isinstance(key, str) and key.isdigit():
                                idx = int(key)
                                if 0 <= idx < len(obj.elements):
                                    obj.elements[idx] = UNDEFINED
                            else:
                                if key in obj.properties:
                                    del obj.properties[key]
                        else:
                            if key in obj.properties:
                                del obj.properties[key]
                        return True
                    return True
                return True

            val = self.evaluate(node.argument, env)
            if op == '!':
                return not js_to_boolean(val)
            if op == '-':
                return -js_to_number(val)
            if op == '+':
                return js_to_number(val)
            if op == 'typeof':
                if val is UNDEFINED: return 'undefined'
                if val is NULL or val is None: return 'object'
                if isinstance(val, bool): return 'boolean'
                if isinstance(val, (int, float)): return 'number'
                if isinstance(val, str): return 'string'
                if isinstance(val, (JSFunction, JSBuiltinFunction)): return 'function'
                if isinstance(val, JSObject): return 'object'
                return 'object'
            raise ValueError(f"Unknown unary operator: {op}")

        if node.type == 'UpdateExpression':
            op = node.operator
            prefix = node.prefix
            
            if node.argument.type == 'Identifier':
                name = node.argument.name
                env_found = env.lookup(name)
                if env_found is None:
                    raise NameError(f"{name} is not defined")
                if name in env_found.is_const:
                    raise TypeError(f"Assignment to constant variable '{name}'")
                    
                old_val = js_to_number(env_found.bindings[name])
                new_val = old_val + 1 if op == '++' else old_val - 1
                env_found.bindings[name] = new_val
                return new_val if prefix else old_val
                
            elif node.argument.type == 'MemberExpression':
                obj = self.evaluate(node.argument.object, env)
                if node.argument.computed:
                    key = self.evaluate(node.argument.property, env)
                else:
                    key = node.argument.property.name
                    
                old_val = js_to_number(get_member_value(obj, key, self))
                new_val = old_val + 1 if op == '++' else old_val - 1
                
                if isinstance(obj, JSObject):
                    obj.set_prop(key, new_val)
                else:
                    raise TypeError("Cannot set property on primitive")
                return new_val if prefix else old_val
                
            raise ValueError(f"Invalid update target: {node.argument.type}")

        if node.type == 'AssignmentExpression':
            right_val = self.evaluate(node.right, env)
            op = node.operator
            
            if node.left.type == 'Identifier':
                name = node.left.name
                env_found = env.lookup(name)
                
                if op == '=':
                    target_val = right_val
                else:
                    curr_val = env_found.bindings[name] if env_found is not None else UNDEFINED
                    if op == '+=': target_val = js_add(curr_val, right_val)
                    elif op == '-=': target_val = js_sub(curr_val, right_val)
                    elif op == '*=': target_val = js_mul(curr_val, right_val)
                    elif op == '/=': target_val = js_div(curr_val, right_val)
                    elif op == '%=': target_val = js_mod(curr_val, right_val)
                    elif op == '**=': target_val = js_pow(curr_val, right_val)
                    
                if env_found is not None:
                    if name in env_found.is_const:
                        raise TypeError(f"Assignment to constant variable '{name}'")
                    env_found.bindings[name] = target_val
                else:
                    global_env = env
                    while global_env.parent:
                        global_env = global_env.parent
                    global_env.bindings[name] = target_val
                return target_val
                
            elif node.left.type == 'MemberExpression':
                obj = self.evaluate(node.left.object, env)
                if node.left.computed:
                    key = self.evaluate(node.left.property, env)
                else:
                    key = node.left.property.name
                    
                if op == '=':
                    target_val = right_val
                else:
                    curr_val = get_member_value(obj, key, self)
                    if op == '+=': target_val = js_add(curr_val, right_val)
                    elif op == '-=': target_val = js_sub(curr_val, right_val)
                    elif op == '*=': target_val = js_mul(curr_val, right_val)
                    elif op == '/=': target_val = js_div(curr_val, right_val)
                    elif op == '%=': target_val = js_mod(curr_val, right_val)
                    elif op == '**=': target_val = js_pow(curr_val, right_val)
                    
                if isinstance(obj, JSObject):
                    obj.set_prop(key, target_val)
                else:
                    raise TypeError(f"Cannot set property on primitive: {obj}")
                return target_val
            
            else:
                if op != '=':
                    raise ValueError(f"Invalid left-hand side in assignment: {node.left.type}")
                self.assign_pattern(node.left, right_val, env, kind='assign')
                return right_val

        raise NotImplementedError(f"AST node type {node.type} execution not implemented.")

    def call_function(self, func, args, this_val=None, is_constructor=False):
        if isinstance(func, JSBuiltinFunction):
            return func.invoke(args, interpreter=self, this_val=this_val, is_constructor=is_constructor)
            
        elif isinstance(func, JSFunction):
            func_env = Environment(parent=func.env, is_block_scope=False)
            
            if func.node.type == 'ArrowFunctionExpression':
                # Lexical this lookup: find nearest defined 'this' in closure scopes
                curr_env = func.env
                lexical_this = UNDEFINED
                while curr_env:
                    if 'this' in curr_env.bindings:
                        lexical_this = curr_env.bindings['this']
                        break
                    curr_env = curr_env.parent
                func_env.define('this', lexical_this)
            else:
                func_env.define('this', this_val if this_val is not None else UNDEFINED)
                
            params = func.node.params
            for i, param in enumerate(params):
                if param.type == 'RestElement':
                    rest_args = args[i:]
                    func_env.define(param.argument.name, JSArray(rest_args))
                    break
                    
                name = None
                default_node = None
                if param.type == 'Identifier':
                    name = param.name
                elif param.type == 'AssignmentPattern':
                    name = param.left.name
                    default_node = param.right
                    
                if i < len(args):
                    val = args[i]
                else:
                    if default_node is not None:
                        val = self.evaluate(default_node, func_env)
                    else:
                        val = UNDEFINED
                func_env.define(name, val)
                
            if func.node.type != 'ArrowFunctionExpression':
                func_env.define('arguments', JSArray(args))
                
            if func.node.body.type == 'BlockStatement':
                try:
                    for stmt in func.node.body.body:
                        self.evaluate(stmt, func_env)
                except ReturnException as e:
                    return e.value
                return UNDEFINED
            else:
                return self.evaluate(func.node.body, func_env)
        else:
            raise TypeError(f"{func} is not a function")


def main():
    if len(sys.argv) > 1:
        # Run code from file
        filename = sys.argv[1]
        try:
            with open(filename, 'r', encoding='utf-8') as f:
                code = f.read()
        except FileNotFoundError:
            print(f"Error: File {filename} not found.")
            sys.exit(1)
    else:
        # Run code from stdin
        code = sys.stdin.read()

    # Parse JavaScript using esprima
    try:
        ast = esprima.parseScript(code)
    except Exception as e:
        sys.stderr.write(f"SyntaxError: {str(e)}\n")
        sys.exit(1)

    # Execute AST using interpreter
    interpreter = JSInterpreter()
    try:
        interpreter.evaluate(ast, interpreter.global_env)
    except Exception as e:
        sys.stderr.write(f"RuntimeError: {str(e)}\n")
        sys.exit(1)


if __name__ == '__main__':
    main()
