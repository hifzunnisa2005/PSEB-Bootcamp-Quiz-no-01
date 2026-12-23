import copy9
d1 = 0
d2 = 3
d3 = 5

BORROWING_LIMIT = 2 + (d3 % 3)
FINE_PER_DAY = 20 + (5 * d2)
GRACE_DAYS = 1 + (d1 % 2)
FINE_BLOCK_LIMIT = 200 + (10 * (d1 + d2 + d3))
SUNDAYS = {1, 8, 15, 22, 29}

STARTING_ITEMS = {
    "EQ03501": {"name": "Arduino kit", "stock": 2},
    "EQ03502": {"name": "Ultrasonic sensor", "stock": 3},
    "EQ03503": {"name": "Temperature sensor", "stock": 2},
    "EQ03504": {"name": "Digital camera", "stock": 1},
    "EQ03505": {"name": "Breadboard", "stock": 4},
    "EQ03506": {"name": "Jumper wire set", "stock": 4},
    "EQ03507": {"name": "Raspberry Pi", "stock": 2},
    "EQ03508": {"name": "Multimeter", "stock": 2},
    "EQ03509": {"name": "Servo motor", "stock": 3},
    "EQ03510": {"name": "Light sensor", "stock": 2},
}

STARTING_STUDENTS = {
    "S001": {"name": "Ayesha Khan", "final_year": True},
    "S002": {"name": "Bilal Ahmed", "final_year": False},
    "S003": {"name": "Hira Malik", "final_year": True},
    "S004": {"name": "Hamza Ali", "final_year": False},
    "S005": {"name": "Iqra Noor", "final_year": False},
    "S006": {"name": "Omar Shah", "final_year": True},
    "S007": {"name": "Sana Raza", "final_year": False},
    "S008": {"name": "Zain Tariq", "final_year": True},
}


class HistoryNode:
    def __init__(self, entry):
        self.entry = entry
        self.next = None


class LinkedHistory:
    def __init__(self):
        self.head = None
        self.tail = None

    def append(self, entry):
        node = HistoryNode(entry)
        if self.head is None:
            self.head = node
            self.tail = node
        else:
            self.tail.next = node
            self.tail = node

    def display(self):
        entries = []
        current = self.head
        while current is not None:
            entries.append(current.entry)
            current = current.next
        return entries


class Stack:
    def __init__(self):
        self.values = []

    def push(self, value):
        self.values.append(value)

    def pop(self):
        if not self.values:
            return None
        return self.values.pop()


class Queue:
    """Wait requests are chosen by the registration-number priority rule."""

    def __init__(self):
        self.requests = []
        self.next_order = 1

    def enqueue(self, student_id, item_code):
        request = {
            "student_id": student_id,
            "item_code": item_code,
            "order": self.next_order,
        }
        self.next_order += 1
        self.requests.append(request)

    def take_next(self, item_code, students):
        best_index = None
        best_priority = None
        for index in range(len(self.requests)):
            request = self.requests[index]
            if request["item_code"] != item_code:
                continue
            student = students[request["student_id"]]
            if d3 % 2 == 0:
                priority = (0 if student["final_year"] else 1, request["order"])
            else:
                priority = (student["late_returns"], request["order"])
            if best_priority is None or priority < best_priority:
                best_index = index
                best_priority = priority

        if best_index is None:
            return None
        return self.requests.pop(best_index)


class LendingSystem:
    def __init__(self):
        self.items = {}
        for code, item in STARTING_ITEMS.items():
            self.items[code] = {
                "name": item["name"],
                "available": item["stock"],
                "borrow_count": 0,
            }

        self.students = {}
        for student_id, student in STARTING_STUDENTS.items():
            self.students[student_id] = {
                "name": student["name"],
                "final_year": student["final_year"],
                "late_returns": 0,
                "unpaid_fines": 0,
                "borrowed": set(),
                "history": LinkedHistory(),
            }

        self.loans = []
        self.waiting_list = Queue()
        self.undo_stack = Stack()

    def _snapshot(self):
        return copy.deepcopy(
            (self.items, self.students, self.loans, self.waiting_list)
        )

    def _save_undo_point(self):
        self.undo_stack.push(self._snapshot())

    def undo(self):
        snapshot = self.undo_stack.pop()
        if snapshot is None:
            return False
        self.items, self.students, self.loans, self.waiting_list = snapshot
        return True

    @staticmethod
    def valid_day(day):
        return 1 <= day <= 30

    @staticmethod
    def chargeable_late_days(due_day, return_day):
        late_days = 0
        day = due_day + 1
        while day <= return_day:
            if day not in SUNDAYS:
                late_days += 1
            day += 1
        return max(0, late_days - GRACE_DAYS)

    def can_borrow(self, student_id, number_of_items):
        student = self.students[student_id]
        if student["unpaid_fines"] > FINE_BLOCK_LIMIT:
            return False, "Unpaid fines are over the loan-blocking limit."
        if len(student["borrowed"]) + number_of_items > BORROWING_LIMIT:
            return False, "This request would go over the borrowing limit."
        return True, ""

    def borrow(self, student_id, item_codes, borrow_day, due_day):
        if student_id not in self.students:
            return False, "Student ID was not found."
        if not item_codes:
            return False, "Choose at least one item."
        if not self.valid_day(borrow_day) or not self.valid_day(due_day):
            return False, "Days must be from 1 to 30."
        if due_day < borrow_day:
            return False, "The due day cannot be before the borrow day."
        if len(set(item_codes)) != len(item_codes):
            return False, "The same item code was entered more than once."

        student = self.students[student_id]
        allowed, reason = self.can_borrow(student_id, len(item_codes))
        if not allowed:
            return False, reason

        for code in item_codes:
            if code not in self.items:
                return False, "Unknown item code: " + code
            if code in student["borrowed"]:
                return False, "You already have this item: " + code
            if self.items[code]["available"] < 1:
                return False, "Not enough stock for " + code + "."

        self._save_undo_point()
        for code in item_codes:
            self.items[code]["available"] -= 1
            self.items[code]["borrow_count"] += 1
            student["borrowed"].add(code)
            self.loans.append(
                {
                    "student_id": student_id,
                    "item_code": code,
                    "borrow_day": borrow_day,
                    "due_day": due_day,
                }
            )
            student["history"].append(
                "Borrowed " + code + " on day " + str(borrow_day)
                + ", due day " + str(due_day)
            )
        return True, "Loan recorded."

    def join_waiting_list(self, student_id, item_code):
        if student_id not in self.students:
            return False, "Student ID was not found."
        if item_code not in self.items:
            return False, "Unknown item code."
        if self.items[item_code]["available"] > 0:
            return False, "This item is available; borrow it instead."
        for request in self.waiting_list.requests:
            if (request["student_id"] == student_id
                    and request["item_code"] == item_code):
                return False, "You are already waiting for this item."
        if item_code in self.students[student_id]["borrowed"]:
            return False, "You already have this item."
        self.waiting_list.enqueue(student_id, item_code)
        return True, "Added to the waiting list."

    def _give_waiting_item(self, item_code, day):
        while self.waiting_list.requests:
            request = self.waiting_list.take_next(item_code, self.students)
            if request is None:
                return
            student_id = request["student_id"]
            student = self.students[student_id]
            allowed, unused_reason = self.can_borrow(student_id, 1)
            if not allowed or item_code in student["borrowed"]:
                continue

            self.items[item_code]["available"] -= 1
            self.items[item_code]["borrow_count"] += 1
            student["borrowed"].add(item_code)
            self.loans.append(
                {
                    "student_id": student_id,
                    "item_code": item_code,
                    "borrow_day": day,
                    "due_day": 30,
                }
            )
            student["history"].append(
                "Received " + item_code + " from the waiting list on day "
                + str(day) + ", due day 30"
            )
            return

    def return_items(self, student_id, item_codes, return_day):
        if student_id not in self.students:
            return False, "Student ID was not found."
        if not item_codes:
            return False, "Choose at least one item to return."
        if not self.valid_day(return_day):
            return False, "The return day must be from 1 to 30."
        if len(set(item_codes)) != len(item_codes):
            return False, "The same item code was entered more than once."

        selected_loans = []
        for code in item_codes:
            found = None
            for loan in self.loans:
                if loan["student_id"] == student_id and loan["item_code"] == code:
                    found = loan
                    break
            if found is None:
                return False, "You do not currently have " + code + "."
            if return_day < found["borrow_day"]:
                return False, "Return day cannot be before the borrow day."
            selected_loans.append(found)

        self._save_undo_point()
        student = self.students[student_id]
        for loan in selected_loans:
            code = loan["item_code"]
            chargeable_days = self.chargeable_late_days(
                loan["due_day"], return_day
            )
            fine = chargeable_days * FINE_PER_DAY
            student["unpaid_fines"] += fine
            if return_day > loan["due_day"]:
                student["late_returns"] += 1

            self.loans.remove(loan)
            student["borrowed"].remove(code)
            self.items[code]["available"] += 1
            student["history"].append(
                "Returned " + code + " on day " + str(return_day)
                + "; fine Rs. " + str(fine)
            )
            self._give_waiting_item(code, return_day)
        total_fine = sum(
            self.chargeable_late_days(loan["due_day"], return_day) * FINE_PER_DAY
            for loan in selected_loans
        )
        return True, "Return recorded. Fine added: Rs. " + str(total_fine)

    def show_inventory(self):
        print("\nItem code | Item | Available | Borrowed")
        for code in self.items:
            item = self.items[code]
            print(
                code, "|", item["name"], "|", item["available"], "|",
                item["borrow_count"]
            )

    def show_students(self):
        print("\nStudent ID | Name | Final year | Active items | Unpaid fines")
        for student_id in self.students:
            student = self.students[student_id]
            print(
                student_id, "|", student["name"], "|",
                "Yes" if student["final_year"] else "No", "|",
                len(student["borrowed"]), "| Rs.", student["unpaid_fines"]
            )

    def show_history(self, student_id):
        if student_id not in self.students:
            print("Student ID was not found.")
            return
        entries = self.students[student_id]["history"].display()
        print("\nLoan history for", self.students[student_id]["name"])
        if not entries:
            print("No loan activity yet.")
        for entry in entries:
            print("-", entry)

    def top_three_items(self):
        remaining = list(self.items.keys())
        answer = []
        for unused in range(3):
            best_index = None
            for index in range(len(remaining)):
                if (best_index is None
                        or self.items[remaining[index]]["borrow_count"]
                        > self.items[remaining[best_index]]["borrow_count"]):
                    best_index = index
            if best_index is None:
                break
            answer.append(remaining.pop(best_index))
        return answer

    def find_item(self, wanted_code):
        codes = list(self.items.keys())
        # Insertion sort prepares the codes for binary search without sort().
        for index in range(1, len(codes)):
            current = codes[index]
            position = index - 1
            while position >= 0 and codes[position] > current:
                codes[position + 1] = codes[position]
                position -= 1
            codes[position + 1] = current

        low = 0
        high = len(codes) - 1
        while low <= high:
            middle = (low + high) // 2
            if codes[middle] == wanted_code:
                return self.items[codes[middle]]
            if codes[middle] < wanted_code:
                low = middle + 1
            else:
                high = middle - 1
        return None


def run_tests():
    def check_rules():
        return (
            BORROWING_LIMIT == 4
            and FINE_PER_DAY == 35
            and GRACE_DAYS == 1
            and FINE_BLOCK_LIMIT == 280
        )

    def check_sunday_and_grace():
        system = LendingSystem()
        return system.chargeable_late_days(3, 10) == 5

    def check_successful_borrow():
        system = LendingSystem()
        success, unused_message = system.borrow(
            "S001", ["EQ03501"], 2, 5
        )
        if not success or system.items["EQ03501"]["available"] != 1:
            return False
        undone = system.undo()
        return (
            undone
            and system.items["EQ03501"]["available"] == 2
            and "EQ03501" not in system.students["S001"]["borrowed"]
        )

    def check_all_or_nothing():
        system = LendingSystem()
        before = system.items["EQ03504"]["available"]
        success, unused_message = system.borrow(
            "S001", ["EQ03501", "EQ03504", "EQ03599"], 2, 5
        )
        return not success and system.items["EQ03504"]["available"] == before

    def check_partial_return_and_fine():
        system = LendingSystem()
        system.borrow("S001", ["EQ03501", "EQ03502"], 2, 3)
        success, unused_message = system.return_items(
            "S001", ["EQ03501"], 10
        )
        return (
            success
            and system.students["S001"]["unpaid_fines"] == 175
            and system.students["S001"]["borrowed"] == {"EQ03502"}
        )

    def check_fine_block():
        system = LendingSystem()
        system.students["S001"]["unpaid_fines"] = FINE_BLOCK_LIMIT + 1
        success, unused_message = system.borrow(
            "S001", ["EQ03501"], 2, 5
        )
        return not success
    def check_undo_return():
        system = LendingSystem()
        system.borrow("S001", ["EQ03501"], 2, 3)
        system.return_items("S001", ["EQ03501"], 10)
        undone = system.undo()
        return (
            undone
            and system.students["S001"]["unpaid_fines"] == 0
            and "EQ03501" in system.students["S001"]["borrowed"]
            and system.items["EQ03501"]["available"] == 1
        )

    def check_waiting_priority_and_search():
        system = LendingSystem()
        system.borrow("S001", ["EQ03504"], 2, 20)
        system.students["S002"]["late_returns"] = 2
        system.students["S003"]["late_returns"] = 0
        system.join_waiting_list("S002", "EQ03504")
        system.join_waiting_list("S003", "EQ03504")
        system.return_items("S001", ["EQ03504"], 3)
        found = system.find_item("EQ03504")
        return (
            "EQ03504" in system.students["S003"]["borrowed"]
            and found is not None
            and found["name"] == "Digital camera"
            and system.find_item("NOT-THERE") is None
            and len(system.top_three_items()) == 3
        )

    tests = [
        ("Personal-number rules", check_rules),
        ("Sunday skipping and grace period", check_sunday_and_grace),
        ("Borrow updates stock", check_successful_borrow),
        ("Borrow request is all-or-nothing", check_all_or_nothing),
        ("Partial return calculates fine", check_partial_return_and_fine),
        ("Over-limit fine blocks borrowing", check_fine_block),
        ("Undo restores return and fine", check_undo_return),
        ("Waiting priority and item reports", check_waiting_priority_and_search),
    ]

    print("Project 1 tests")
    for name, test in tests:
        try:
            passed = test()
        except AssertionError:
            passed = False
        print(("PASS" if passed else "FAIL") + " - " + name)


def ask_codes(prompt):
    entered = input(prompt).strip()
    return [code.strip().upper() for code in entered.split(",") if code.strip()]


def main():
    system = LendingSystem()
    run_tests()

    while True:
        print(
            "\n=== Lab Equipment Lending ==="
            "\n1. Show inventory"
            "\n2. Show students"
            "\n3. Borrow items"
            "\n4. Return items"
            "\n5. Join waiting list"
            "\n6. Show student history"
            "\n7. Borrowing report"
            "\n8. Search item code"
            "\n9. Undo last borrow or return"
            "\n0. Exit"
        )
        choice = input("Choose an option: ").strip()
        if choice == "1":
            system.show_inventory()
        elif choice == "2":
            system.show_students()
        elif choice == "3":
            student_id = input("Student ID: ").strip().upper()
            codes = ask_codes("Item codes (comma-separated): ")
            try:
                borrow_day = int(input("Borrow day (1-30): "))
                due_day = int(input("Due day (1-30): "))
            except ValueError:
                print("Please enter day numbers.")
                continue
            success, message = system.borrow(
                student_id, codes, borrow_day, due_day
            )
            print(message)
            if success:
                print("All requested items were borrowed.")
        elif choice == "4":
            student_id = input("Student ID: ").strip().upper()
            codes = ask_codes("Item codes to return (comma-separated): ")
            try:
                return_day = int(input("Return day (1-30): "))
            except ValueError:
                print("Please enter a day number.")
                continue
            success, message = system.return_items(
                student_id, codes, return_day
            )
            print(message)
            if success:
                print("Any eligible waiting student received the item automatically.")
        elif choice == "5":
            student_id = input("Student ID: ").strip().upper()
            item_code = input("Item code: ").strip().upper()
            success, message = system.join_waiting_list(student_id, item_code)
            print(message)
            if success:
                print("When issued automatically, the due day is day 30.")
        elif choice == "6":
            system.show_history(input("Student ID: ").strip().upper())
        elif choice == "7":
            print("\nTop 3 most borrowed items")
            for code in system.top_three_items():
                item = system.items[code]
                print(code, "-", item["name"], "(", item["borrow_count"], "loans)")
        elif choice == "8":
            code = input("Item code to find: ").strip().upper()
            item = system.find_item(code)
            if item is None:
                print("Item code was not found.")
            else:
                print(code, "-", item["name"], "| Available:", item["available"])
        elif choice == "9":
            if system.undo():
                print("The last borrow or return was undone.")
            else:
                print("There is no borrow or return to undo.")
        elif choice == "0":
            print("Goodbye.")
            break
        else:
            print("Please choose one of the listed options.")

if __name__ == "__main__":
    main()
