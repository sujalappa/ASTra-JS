import subprocess
import sys

# Define the 5 Test Cases
TEST_CASES = [
    {
        "id": 1,
        "name": "Odd / Even Checker",
        "code": """let num = 7; 
if (num % 2 === 0) { 
    console.log(num + " is Even"); 
} else { 
    console.log(num + " is Odd"); 
}""",
        "expected": "7 is Odd\n"
    },
    {
        "id": 2,
        "name": "Triangle Pattern using For Loop",
        "code": """for (let i = 1; i <= 5; i++) { 
    let row = ""; 
  
    for (let j = 1; j <= i; j++) { 
        row += "*"; 
    } 
  
    console.log(row); 
}""",
        "expected": "*\n**\n***\n****\n*****\n"
    },
    {
        "id": 3,
        "name": "Armstrong Number",
        "code": """function isArmstrong(num) { let temp = num; let sum = 0; 
while (temp > 0) {
    let digit = temp % 10;
    sum += digit ** 3;
    temp = Math.floor(temp / 10);
}

return sum === num;
  
} 
console.log(isArmstrong(153));
console.log(isArmstrong(123));""",
        "expected": "true\nfalse\n"
    },
    {
        "id": 4,
        "name": "Array Reverse",
        "code": """let arr = [1, 2, 3, 4, 5]; 
let reversed = [...arr].reverse(); 
console.log("Original: " + arr.join(", ")); 
console.log("Reversed: " + reversed.join(", "));""",
        "expected": "Original: 1, 2, 3, 4, 5\nReversed: 5, 4, 3, 2, 1\n"
    },
    {
        "id": 5,
        "name": "String Palindrome Check",
        "code": """let str = "racecar"; 
let reversed = str.split("").reverse().join(""); 
if (str === reversed) { 
    console.log(str + " is a Palindrome"); 
} else { 
    console.log(str + " is not a Palindrome"); 
}""",
        "expected": "racecar is a Palindrome\n"
    }
]

def run_test_case(tc):
    print(f"Running TC-{tc['id']}: {tc['name']}...")
    
    # Run the interpreter as a subprocess, feeding the JS code via stdin
    proc = subprocess.Popen(
        [sys.executable, "interpreter.py"],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        encoding="utf-8"
    )
    
    stdout, stderr = proc.communicate(input=tc['code'])
    
    # Normalize line endings to \n
    stdout_normalized = stdout.replace("\r\n", "\n")
    expected_normalized = tc['expected'].replace("\r\n", "\n")
    
    if proc.returncode != 0:
        print(f"[ERROR] Failed (Interpreter Error)")
        print(f"stderr:\n{stderr}")
        return False
        
    if stdout_normalized != expected_normalized:
        print(f"[FAIL] Failed (Output Mismatch)")
        print(f"Expected:\n{repr(expected_normalized)}")
        print(f"Got:\n{repr(stdout_normalized)}")
        return False
        
    print(f"[PASS] Passed!")
    return True

def main():
    all_passed = True
    for tc in TEST_CASES:
        if not run_test_case(tc):
            all_passed = False
        print("-" * 40)
        
    if all_passed:
        print("All 5 sample test cases passed successfully!")
        sys.exit(0)
    else:
        print("Some test cases failed.")
        sys.exit(1)

if __name__ == '__main__':
    main()
