"""
Sabrina Reed
slreed6@dmacc.edu
Emergency Room Triage System
Data Structures Final - CSIS 153

Data Structures:
- Hash map: checks in patients by ID and creates new records.
- Min-heap: places patients in the queue by urgency (1 = most critical, 5 = least critical).

Sorting Algorithm
- Merge sort: orders patients with the same urgency by arrival time.
"""

# template for storing the patient record information, each patient checked in to go into 
# the hash map and min-heap
class Patient:
    def __init__(self, patient_id, name):
        self.id = patient_id
        self.name = name
        self.urgency = None
        self.arrival_time = None
        self.waiting = False

    def __str__(self):
        return (f"[Urgency {self.urgency}] {self.name} "
                f"(ID {self.id}, arrival #{self.arrival_time})")


# stack for the undo history, the last action pushed is the first one popped
class Stack:
    def __init__(self):
        self.items = []

    def push(self, item):
        self.items.append(item)   # new item goes on top

    def pop(self):
        return self.items.pop()   # take the top item off

    def is_empty(self):
        return len(self.items) == 0


class EmergencyRoom:
    def __init__(self):
        self.patients = {}       # hash map: patient ID for Patient record
        self.heap = []           # min-heap ordered by urgency
        self.clock = 0           # counts arrivals in order
        self.history = Stack()   # undo stack: most recent action on top

    # Check in process using a hash map
    def check_in(self, patient_id, name, urgency):
        if urgency < 1 or urgency > 5:
            return f"Invalid urgency {urgency} for {name}. Use 1 (most critical) to 5."

        if patient_id in self.patients:
            patient = self.patients[patient_id]
            if patient.waiting:
                return f"{patient.name} (ID {patient_id}) is already waiting."
            msg = f"Existing record found for {patient.name} (ID {patient_id})."
            is_new = False
        else:
            patient = Patient(patient_id, name)
            self.patients[patient_id] = patient
            msg = f"New record created for {name} (ID {patient_id})."
            is_new = True

        # save what this check-in is about to change so it can be undone
        self.history.push(("check_in", patient, is_new,
                           patient.urgency, patient.arrival_time, self.clock))

        patient.urgency = urgency   # urgency is assigned by the nurse
        self.clock += 1
        patient.arrival_time = self.clock
        patient.waiting = True
        self.heap_insert(patient)
        return msg

    # Heap for placing patients in queue by urgency
    def heap_insert(self, patient):
        self.heap.append(patient)
        self.bubble_up(len(self.heap) - 1)

    def heap_remove_top(self):
        top = self.heap[0]
        last = self.heap.pop()
        if self.heap:
            self.heap[0] = last
            self.bubble_down(0)
        return top

    # Removes one patient from anywhere in the heap (used by undo).
    # Finding them is a linear search, then the heap is fixed in O(log n).
    def heap_remove(self, patient):
        i = 0
        while self.heap[i] is not patient:
            i += 1
        last = self.heap.pop()
        if i < len(self.heap):
            # fill the gap with the last patient, then move them up or down
            # to wherever they belong
            self.heap[i] = last
            self.bubble_up(i)
            self.bubble_down(i)

    def bubble_up(self, i):
        # bubble up while this patient is more urgent than its parent
        while i > 0:
            parent = (i - 1) // 2
            if self.heap[i].urgency < self.heap[parent].urgency:
                self.heap[i], self.heap[parent] = self.heap[parent], self.heap[i]
                i = parent
            else:
                break

    def bubble_down(self, i):
        # bubble down while a child is more urgent
        while True:
            left = 2 * i + 1
            right = 2 * i + 2
            smallest = i
            if left < len(self.heap) and self.heap[left].urgency < self.heap[smallest].urgency:
                smallest = left
            if right < len(self.heap) and self.heap[right].urgency < self.heap[smallest].urgency:
                smallest = right
            if smallest == i:
                break
            self.heap[i], self.heap[smallest] = self.heap[smallest], self.heap[i]
            i = smallest

    # Merge sort for sorting based on urgency, then arrival time
    def merge_sort(self, patient_list):
        if len(patient_list) <= 1:
            return patient_list
        mid = len(patient_list) // 2
        left = self.merge_sort(patient_list[:mid])
        right = self.merge_sort(patient_list[mid:])
        return self.merge(left, right)

    def merge(self, left, right):
        result = []
        i = j = 0
        while i < len(left) and j < len(right):
            a, b = left[i], right[j]
            if a.urgency < b.urgency or (
                a.urgency == b.urgency and a.arrival_time <= b.arrival_time
            ):
                result.append(a)   # same urgency, earlier arrival first
                i += 1
            else:
                result.append(b)
                j += 1
        result.extend(left[i:])
        result.extend(right[j:])
        return result

    # Calling next patient queue operations
    def call_next_patient(self):
        if not self.heap:
            return None

        # The heap gives the most urgent level. Pull out every patient
        # tied at that level, then merge sort them by arrival time.
        top_urgency = self.heap[0].urgency
        tied = []
        while self.heap and self.heap[0].urgency == top_urgency:
            tied.append(self.heap_remove_top())

        tied = self.merge_sort(tied)
        next_patient = tied[0]

        for patient in tied[1:]: 
            self.heap_insert(patient)

        next_patient.waiting = False
        self.history.push(("call", next_patient))   # save so the call can be undone
        return next_patient

    def get_ordered_queue(self):
        return self.merge_sort(list(self.heap))   # sorted copy of the heap

    # Undo the most recent check-in or call by popping it off the stack
    def undo(self):
        if self.history.is_empty():
            return "Nothing to undo."

        action = self.history.pop()

        if action[0] == "check_in":
            _, patient, is_new, old_urgency, old_arrival, old_clock = action
            self.heap_remove(patient)   # take them back out of the queue
            self.clock = old_clock
            if is_new:
                del self.patients[patient.id]   # remove the record that was just made
            else:
                # put the existing record back the way it was before this check-in
                patient.urgency = old_urgency
                patient.arrival_time = old_arrival
                patient.waiting = False
            return f"Undid check-in for {patient.name} (ID {patient.id})."

        # otherwise the last action was a call, so put that patient back in line
        # with their original urgency and arrival number
        _, patient = action
        patient.waiting = True
        self.heap_insert(patient)
        return f"Undid call: {patient.name} is back on the waiting list."


# GUI setup
import tkinter as tk
from tkinter import ttk, messagebox


class ERApp:
    def __init__(self, root):
        self.er = EmergencyRoom()
        self.root = root
        root.title("Emergency Room Queue")
        root.geometry("620x480")

        # Check in fields
        form = ttk.LabelFrame(root, text="Patient check-in", padding=10)
        form.pack(fill="x", padx=10, pady=10)

        ttk.Label(form, text="Patient ID:").grid(row=0, column=0, sticky="w")
        self.id_entry = ttk.Entry(form, width=12)
        self.id_entry.grid(row=0, column=1, padx=5, pady=3)

        ttk.Label(form, text="Name:").grid(row=0, column=2, sticky="w")
        self.name_entry = ttk.Entry(form, width=20)
        self.name_entry.grid(row=0, column=3, padx=5, pady=3)

        ttk.Label(form, text="Urgency (1 = most critical):").grid(
            row=1, column=0, columnspan=2, sticky="w")
        self.urgency_box = ttk.Combobox(
            form, values=[1, 2, 3, 4, 5], width=5, state="readonly")
        self.urgency_box.current(2)
        self.urgency_box.grid(row=1, column=2, sticky="w", padx=5, pady=3)

        ttk.Button(form, text="Check in", command=self.check_in).grid(
            row=1, column=3, sticky="e", padx=5)

        # Waiting list queue window
        queue_frame = ttk.LabelFrame(root, text="Waiting list (in order seen)", padding=10)
        queue_frame.pack(fill="both", expand=True, padx=10)

        columns = ("pos", "urgency", "name", "id", "arrival")
        self.table = ttk.Treeview(queue_frame, columns=columns, show="headings", height=8)
        headings = ["#", "Urgency", "Name", "ID", "Arrival"]
        widths = [40, 70, 200, 80, 70]
        for col, text, w in zip(columns, headings, widths):
            self.table.heading(col, text=text)
            self.table.column(col, width=w, anchor="center")
        self.table.pack(fill="both", expand=True)

        # controls at the bottom for calling next patient
        bottom = ttk.Frame(root, padding=10)
        bottom.pack(fill="x")
        ttk.Button(bottom, text="Call next patient", command=self.call_next).pack(side="left")
        # undo button starts greyed out because nothing has happened yet
        self.undo_button = ttk.Button(bottom, text="Undo", command=self.undo)
        self.undo_button.pack(side="left", padx=(5, 0))
        self.undo_button.state(["disabled"])
        root.bind("<Control-z>", lambda event: self.undo())   # Ctrl+Z also undoes
        self.status = ttk.Label(bottom, text="Ready.")
        self.status.pack(side="left", padx=15)

        self.id_entry.focus()

    def check_in(self):
        id_text = self.id_entry.get().strip()
        name = self.name_entry.get().strip()

        if not id_text.isdigit():
            messagebox.showerror("Check-in error", "Patient ID must be a number.")
            return
        if not name:
            messagebox.showerror("Check-in error", "Please enter a name.")
            return

        message = self.er.check_in(int(id_text), name, int(self.urgency_box.get()))
        self.status.config(text=message)

        self.id_entry.delete(0, tk.END)
        self.name_entry.delete(0, tk.END)
        self.id_entry.focus()
        self.refresh_table()

    def call_next(self):
        patient = self.er.call_next_patient()
        if patient is None:
            self.status.config(text="No patients waiting.")
        else:
            self.status.config(text=f"Now seeing: {patient.name} (urgency {patient.urgency})")
            messagebox.showinfo("Next patient",
                                f"Now seeing {patient.name}\n"
                                f"ID {patient.id}, urgency {patient.urgency}")
        self.refresh_table()

    def undo(self):
        message = self.er.undo()
        self.status.config(text=message)
        self.refresh_table()

    def refresh_table(self):
        for row in self.table.get_children():
            self.table.delete(row)
        for pos, p in enumerate(self.er.get_ordered_queue(), start=1):
            self.table.insert("", tk.END,
                              values=(pos, p.urgency, p.name, p.id, p.arrival_time))

        # undo button is only clickable when the stack has something on it
        if self.er.history.is_empty():
            self.undo_button.state(["disabled"])
        else:
            self.undo_button.state(["!disabled"])


if __name__ == "__main__":
    root = tk.Tk()
    ERApp(root)
    root.mainloop()