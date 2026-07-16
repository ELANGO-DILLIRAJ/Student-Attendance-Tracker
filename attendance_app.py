import csv
import datetime
import os
import tkinter as tk
from tkinter import messagebox, ttk

# ---------------------------------------------------------
# Configuration & Sample Data
# ---------------------------------------------------------
CSV_FILENAME = "attendance_history.csv"

# You can modify this dictionary to add or edit groups and student names.
STUDENT_GROUPS = {
    "PILOT BATCH _AI & DS-SNB 401": [
        ("110725102057", "ELANGO N D"),
        ("110725102058", "ETHAMUKKALA LATHESH KUMAR"),
        ("110725102059", "FARHA BANU F"),
        ("110725102062", "GIRINATH S"),
        ("110725102063", "GOGULA SRIJA"),
        ("110725102064", "GOKUL R"),
        ("110725102065", "GOKUL S"),
        ("110725102067", "GOMATHA PRIYAN G U"),
        ("110725102068", "GOPINAATH N"),
        ("110725102069", "GOWTHAM T"),
        ("110725102070", "GURUPRAKASH R"),
        ("110725102071", "HAMELEE S"),
        ("110725102072", "HARI PRASATH B"),
        ("110725102073", "HARIHARAN E"),
        ("110725102074", "HARIHARAN M"),
        ("110725102075", "HARIHARAN R G"),
        ("110725102076", "HARIHARAN S"),
        ("110725102077", "HARINI B"),
        ("110725102078", "HARINI SAKTHI V"),
        ("110725102079", "HARINI T"),
        ("110725102080", "HARISH B"),
        ("110725102081", "HARISH D"),
        ("110725102084", "HEMACHANDRAN S"),
        ("110725102085", "HEMAVARSHINI S"),
        ("110725102086", "HEMAVATHI E"),
        ("110725102087", "HEMNATH N"),
        ("110725102090", "INDHIRA S"),
        ("110725102092", "ISHWARYA S"),
        ("110725102093", "JAGADEEP P")
    ]
}


# ---------------------------------------------------------
# Custom Modern UI Component Helpers
# ---------------------------------------------------------
class ModernButton(tk.Button):
    """
    A custom flat-design tk.Button that supports custom backgrounds, 
    hover actions, hand cursor, and consistent font styling.
    """
    def __init__(self, master, text, command, bg_color="#0d9488", fg_color="#ffffff", hover_bg="#0f766e", **kwargs):
        super().__init__(
            master, 
            text=text, 
            command=command,
            bg=bg_color,
            fg=fg_color,
            activebackground=hover_bg,
            activeforeground=fg_color,
            font=("Segoe UI", 10, "bold"),
            relief="flat",
            borderwidth=0,
            cursor="hand2",
            padx=15,
            pady=8,
            **kwargs
        )
        self.bg_color = bg_color
        self.hover_bg = hover_bg
        self.bind("<Enter>", self._on_enter)
        self.bind("<Leave>", self._on_leave)

    def _on_enter(self, event):
        self.configure(bg=self.hover_bg)

    def _on_leave(self, event):
        self.configure(bg=self.bg_color)


class SecondaryButton(ModernButton):
    """
    A slate-gray secondary button subclass of ModernButton.
    """
    def __init__(self, master, text, command, **kwargs):
        super().__init__(
            master, 
            text=text, 
            command=command, 
            bg_color="#64748b", 
            fg_color="#ffffff", 
            hover_bg="#475569", 
            **kwargs
        )


class StatusBadge(tk.Label):
    """
    A custom status badge that acts as a modern toggle button (pills style).
    Displays "✓ Present" in blue, or "✗ Absent" in red with smooth color transitions.
    """
    def __init__(self, master, var, bg_color="#ffffff", **kwargs):
        self.var = var
        self.row_bg = bg_color
        
        super().__init__(
            master,
            font=("Segoe UI", 9, "bold"),
            relief="flat",
            borderwidth=0,
            padx=12,
            pady=4,
            cursor="hand2",
            **kwargs
        )
        
        self.bind("<Button-1>", self._on_click)
        self.bind("<Enter>", self._on_enter)
        self.bind("<Leave>", self._on_leave)
        
        self.update_state()

    def update_state(self):
        if self.var.get():
            self.config(
                text="✓ Present",
                bg="#e0f2fe",       # Sky-100 (light blue)
                fg="#0369a1"        # Sky-800 (deep blue)
            )
        else:
            self.config(
                text="✗ Absent",
                bg="#fee2e2",       # Red-100
                fg="#991b1b"        # Red-800
            )

    def _on_click(self, event):
        self.var.set(not self.var.get())
        self.update_state()

    def _on_enter(self, event):
        if self.var.get():
            self.config(bg="#bae6fd")  # Sky-200 hover
        else:
            self.config(bg="#fecaca")  # Red-200 hover

    def _on_leave(self, event):
        self.update_state()


class ScrollableFrame(tk.Frame):
    """
    A container that embeds a scrollable canvas, facilitating
    scrolling through elements when student lists get long.
    """
    def __init__(self, container, *args, **kwargs):
        super().__init__(container, bg="#ffffff", *args, **kwargs)
        
        self.canvas = tk.Canvas(self, borderwidth=0, highlightthickness=0, bg="#ffffff")
        # Set fine scroll increments for buttery smooth pixel-level scrolling
        self.canvas.configure(yscrollincrement=4)
        
        # Flat styled native tk.Scrollbar for guaranteed visibility & theme integration
        self.scrollbar = tk.Scrollbar(
            self, 
            orient="vertical", 
            command=self.canvas.yview,
            bg="#bfdbfe",
            troughcolor="#eff6ff",
            activebackground="#3b82f6",
            bd=0,
            width=11,
            highlightthickness=0
        )
        self.scrollable_frame = tk.Frame(self.canvas, bg="#ffffff")

        # Re-configure scroll region when frame size changes
        self.scrollable_frame.bind(
            "<Configure>",
            lambda e: self.canvas.configure(
                scrollregion=self.canvas.bbox("all")
            )
        )

        self.canvas_window = self.canvas.create_window((0, 0), window=self.scrollable_frame, anchor="nw")
        
        # Bind canvas resize to stretch the inner frame to canvas width
        self.canvas.bind('<Configure>', self._on_canvas_configure)
        self.canvas.configure(yscrollcommand=self.scrollbar.set)

        self.canvas.pack(side="left", fill="both", expand=True)
        self.scrollbar.pack(side="right", fill="y", padx=(2, 0))
        
        # Bind mousewheel when hovering over the widget
        self.scrollable_frame.bind("<Enter>", self._bind_mousewheel)
        self.scrollable_frame.bind("<Leave>", self._unbind_mousewheel)
        self.canvas.bind("<Enter>", self._bind_mousewheel)
        self.canvas.bind("<Leave>", self._unbind_mousewheel)

    def _on_canvas_configure(self, event):
        self.canvas.itemconfigure(self.canvas_window, width=event.width)

    def _bind_mousewheel(self, event):
        self.canvas.bind_all("<MouseWheel>", self._on_mousewheel)

    def _unbind_mousewheel(self, event):
        self.canvas.unbind_all("<MouseWheel>")

    def _on_mousewheel(self, event):
        if self.canvas.winfo_exists():
            # Standard mousewheel notch is 120. Scroll by 10 increments (40 pixels) smoothly.
            if abs(event.delta) >= 120:
                amount = int(-1 * (event.delta / 120) * 10)
            else:
                amount = int(-1 * event.delta * 2)
            if amount == 0:
                amount = -1 if event.delta > 0 else 1
            self.canvas.yview_scroll(amount, "units")


# ---------------------------------------------------------
# Main Application Class
# ---------------------------------------------------------
class AttendanceApp(tk.Tk):
    def __init__(self):
        super().__init__()
        
        # Window configuration
        self.title("Present! - Attendance Tracker")
        
        # Load window icon if present in the directory
        if os.path.exists("icon.ico"):
            try:
                self.iconbitmap("icon.ico")
            except Exception:
                pass
                
        # Center the window on screen with standard size
        width = 600
        height = 650
        screen_width = self.winfo_screenwidth()
        screen_height = self.winfo_screenheight()
        x = (screen_width - width) // 2
        y = (screen_height - height) // 2
        self.geometry(f"{width}x{height}+{x}+{y}")
        self.minsize(550, 600)
        
        # Configure layout styling base
        self.setup_styles()
        
        # Set background of root window
        self.configure(bg="#eff6ff")
        
        # Track state for student status
        self.student_vars = {}
        
        # Build UI Elements
        self.build_ui()
        
        # Select first group and build checklist
        if STUDENT_GROUPS:
            first_group = list(STUDENT_GROUPS.keys())[0]
            self.group_combobox.set(first_group)
            self.on_group_changed()

    def setup_styles(self):
        """
        Setup TTK custom style mappings to give the app a clean, modern aesthetic.
        """
        self.style = ttk.Style()
        self.style.theme_use("clam")
        
        # Frame Backgrounds (soft glass-like blue-gray background)
        self.style.configure("Main.TFrame", background="#eff6ff")
        
        # Font Configuration
        self.style.configure("TLabel", background="#eff6ff", foreground="#1e3a8a", font=("Segoe UI", 10))
        self.style.configure("Header.TLabel", background="#eff6ff", foreground="#1e3a8a", font=("Segoe UI", 20, "bold"))
        self.style.configure("Subheader.TLabel", background="#eff6ff", foreground="#3b82f6", font=("Segoe UI", 10))
        self.style.configure("FormLabel.TLabel", background="#ffffff", foreground="#1e3a8a", font=("Segoe UI", 10, "bold"))
        
        # Treeview formatting for historical view (web-like 30px row height)
        self.style.configure("Treeview", 
                             background="#ffffff", 
                             foreground="#1e2937", 
                             rowheight=30, 
                             fieldbackground="#ffffff", 
                             font=("Segoe UI", 10))
        self.style.map("Treeview", background=[("selected", "#3b82f6")], foreground=[("selected", "#ffffff")])
        self.style.configure("Treeview.Heading", 
                             background="#e0f2fe", 
                             foreground="#1e3a8a", 
                             font=("Segoe UI", 10, "bold"),
                             borderwidth=1)
        
        # Combobox and Entry styles under clam
        self.style.configure("TCombobox", fieldbackground="#ffffff", bordercolor="#bfdbfe", lightcolor="#bfdbfe", darkcolor="#bfdbfe", arrowsize=12, padding=5)
        self.style.configure("TEntry", fieldbackground="#ffffff", bordercolor="#bfdbfe", lightcolor="#bfdbfe", darkcolor="#bfdbfe", padding=5)
        
        # Custom sleek flat scrollbar styling
        self.style.configure(
            "Vertical.TScrollbar", 
            troughcolor="#eff6ff", 
            background="#bfdbfe", 
            bordercolor="#bfdbfe",
            arrowcolor="#1e3a8a",
            lightcolor="#eff6ff",
            darkcolor="#eff6ff",
            arrowsize=10
        )

    def build_ui(self):
        """
        Constructs the main dashboard UI.
        """
        # Outer Padding Container
        main_frame = ttk.Frame(self, style="Main.TFrame")
        main_frame.pack(fill="both", expand=True, padx=20, pady=20)
        
        # 1. Top Header Area
        header_frame = ttk.Frame(main_frame, style="Main.TFrame")
        header_frame.pack(fill="x", pady=(0, 15))
        
        title_label = ttk.Label(header_frame, text="Present!", style="Header.TLabel")
        title_label.pack(anchor="w")
        
        desc_label = ttk.Label(header_frame, text="Mark and keep track of student attendance records locally.", style="Subheader.TLabel")
        desc_label.pack(anchor="w")

        # 2. Control Form Card (White background card containing Date and Group dropdown)
        form_card = tk.Frame(main_frame, bg="#ffffff", highlightbackground="#bfdbfe", highlightthickness=1, bd=0)
        form_card.pack(fill="x", pady=(0, 15))
        
        # Top Accent Bar for Form Card (glassy sky blue)
        form_accent = tk.Frame(form_card, bg="#3b82f6", height=3)
        form_accent.pack(fill="x", side="top")
        
        # Sub-container for padding inside the card
        form_padding = tk.Frame(form_card, bg="#ffffff")
        form_padding.pack(fill="both", expand=True, padx=15, pady=15)
        
        # Row 1: Date & Group Labels
        lbl_date = ttk.Label(form_padding, text="Date (YYYY-MM-DD)", style="FormLabel.TLabel")
        lbl_date.grid(row=0, column=0, sticky="w", padx=(0, 10), pady=(0, 4))
        
        lbl_group = ttk.Label(form_padding, text="Select Group/Class", style="FormLabel.TLabel")
        lbl_group.grid(row=0, column=1, sticky="w", padx=(10, 0), pady=(0, 4))
        
        # Row 2: Date Entry & Combobox Inputs
        # Date Input Entry pre-populated with today's date
        self.date_entry = ttk.Entry(form_padding, width=22, font=("Segoe UI", 10))
        self.date_entry.grid(row=1, column=0, sticky="ew", padx=(0, 10))
        today_str = datetime.date.today().strftime("%Y-%m-%d")
        self.date_entry.insert(0, today_str)
        
        # Combobox dropdown
        self.group_combobox = ttk.Combobox(
            form_padding, 
            values=list(STUDENT_GROUPS.keys()), 
            state="readonly", 
            font=("Segoe UI", 10)
        )
        self.group_combobox.grid(row=1, column=1, sticky="ew", padx=(10, 0))
        self.group_combobox.bind("<<ComboboxSelected>>", self.on_group_changed)
        
        # Configure grid weight so inputs stretch equally
        form_padding.columnconfigure(0, weight=1)
        form_padding.columnconfigure(1, weight=1)
        
        # 3. Middle Area - Scrollable Checklist
        lbl_checklist = ttk.Label(main_frame, text="Students Checklist", style="FormLabel.TLabel")
        lbl_checklist.pack(anchor="w", pady=(0, 5))
        
        checklist_card = tk.Frame(main_frame, bg="#ffffff", highlightbackground="#bfdbfe", highlightthickness=1, bd=0)
        checklist_card.pack(fill="both", expand=True, pady=(0, 20))
        
        # Top Accent Bar for Checklist Card (glassy soft blue)
        list_accent = tk.Frame(checklist_card, bg="#60a5fa", height=3)
        list_accent.pack(fill="x", side="top")
        
        self.scroll_frame = ScrollableFrame(checklist_card)
        self.scroll_frame.pack(fill="both", expand=True, padx=2, pady=2)
        
        # 4. Bottom Controls Panel
        btn_frame = ttk.Frame(main_frame, style="Main.TFrame")
        btn_frame.pack(fill="x", side="bottom")
        
        self.btn_view_history = SecondaryButton(btn_frame, text="View History", command=self.show_history_window)
        self.btn_view_history.pack(side="left")
        
        self.btn_save = ModernButton(btn_frame, text="Save Attendance", command=self.save_attendance)
        self.btn_save.pack(side="right")

    def on_group_changed(self, event=None):
        """
        Invoked when the group selection combobox is changed. 
        Clears the current student list and rebuilds the scrollable checklist.
        """
        # Clear existing rows in the scrollable checklist container
        for child in self.scroll_frame.scrollable_frame.winfo_children():
            child.destroy()
            
        group_name = self.group_combobox.get()
        students = STUDENT_GROUPS.get(group_name, [])
        
        self.student_vars = {}
        
        if not students:
            lbl_empty = tk.Label(
                self.scroll_frame.scrollable_frame, 
                text="No students found in this group.", 
                font=("Segoe UI", 11, "italic"),
                bg="#ffffff",
                fg="#9ca3af"
            )
            lbl_empty.pack(pady=40)
            return

        # Populating checkboxes for each student in the selected class group
        for index, student_data in enumerate(students):
            reg_no, student_name = student_data
            
            # Alternating background colors for high readability (zebra striping)
            bg_color = "#ffffff" if index % 2 == 0 else "#f8fafc"
            
            row_frame = tk.Frame(self.scroll_frame.scrollable_frame, bg=bg_color, bd=0)
            row_frame.pack(fill="x", pady=1, padx=2)
            
            # Left side: Register Number
            lbl_reg = tk.Label(
                row_frame, 
                text=reg_no, 
                font=("Segoe UI", 10, "bold"), 
                bg=bg_color, 
                fg="#64748b", 
                anchor="w",
                padx=15,
                pady=10,
                width=15
            )
            lbl_reg.pack(side="left")
            
            # Left side: Student Name
            lbl_student = tk.Label(
                row_frame, 
                text=student_name, 
                font=("Segoe UI", 11), 
                bg=bg_color, 
                fg="#334155", 
                anchor="w",
                pady=10
            )
            lbl_student.pack(side="left", fill="x", expand=True)
            
            # Right side: Interactive Toggle Badge
            var = tk.BooleanVar(value=True)
            self.student_vars[(reg_no, student_name)] = var
            
            badge = StatusBadge(row_frame, var, bg_color=bg_color)
            badge.pack(side="right", padx=15, pady=8)
            
            # Hover bindings for full row highlight (Slate-100 highlight effect)
            def make_hover_handlers(rf=row_frame, lbl1=lbl_reg, lbl2=lbl_student, orig_bg=bg_color):
                def on_enter(e):
                    rf.config(bg="#f1f5f9")
                    lbl1.config(bg="#f1f5f9")
                    lbl2.config(bg="#f1f5f9")
                def on_leave(e):
                    rf.config(bg=orig_bg)
                    lbl1.config(bg=orig_bg)
                    lbl2.config(bg=orig_bg)
                return on_enter, on_leave
                
            enter_handler, leave_handler = make_hover_handlers()
            row_frame.bind("<Enter>", enter_handler)
            row_frame.bind("<Leave>", leave_handler)
            lbl_reg.bind("<Enter>", enter_handler)
            lbl_reg.bind("<Leave>", leave_handler)
            lbl_student.bind("<Enter>", enter_handler)
            lbl_student.bind("<Leave>", leave_handler)

    def save_attendance(self):
        """
        Saves current checklist choices to the local CSV.
        """
        date_str = self.date_entry.get().strip()
        group_name = self.group_combobox.get()
        
        # 1. Inputs validation
        try:
            datetime.datetime.strptime(date_str, "%Y-%m-%d")
        except ValueError:
            messagebox.showerror(
                "Invalid Date", 
                "Please format the date exactly as YYYY-MM-DD (e.g. 2026-06-30)."
            )
            return

        if not group_name:
            messagebox.showerror(
                "Missing Selection", 
                "Please select a Group/Class from the drop-down menu."
            )
            return

        if not self.student_vars:
            messagebox.showerror(
                "Empty Group", 
                "There are no students listed to save."
            )
            return

        # 2. Gather attendance records
        records = []
        for (reg_no, name), var in self.student_vars.items():
            status = "Present" if var.get() else "Absent"
            records.append({
                "Date": date_str,
                "Group": group_name,
                "Reg No": reg_no,
                "Student Name": name,
                "Status": status
            })

        # 3. Write/Append to CSV
        file_exists = os.path.exists(CSV_FILENAME)
        try:
            with open(CSV_FILENAME, mode="a", newline="", encoding="utf-8") as csvfile:
                fieldnames = ["Date", "Group", "Reg No", "Student Name", "Status"]
                writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
                
                # Write header if file is freshly created
                if not file_exists:
                    writer.writeheader()
                    
                for rec in records:
                    writer.writerow(rec)
            
            messagebox.showinfo(
                "Attendance Saved", 
                f"Successfully saved {len(records)} records for '{group_name}' on {date_str}!"
            )
        except Exception as e:
            messagebox.showerror(
                "File Write Error", 
                f"Could not save records to '{CSV_FILENAME}'. Check if the file is locked or open in Excel.\nError: {e}"
            )

    def show_history_window(self):
        """
        Creates a custom modal window showcasing the historical records.
        Features a dual-pane layout: unique dates on the left, and student records 
        filtered by group, status (Present/Absent), search query, and date on the right.
        """
        history_win = tk.Toplevel(self)
        history_win.title("Attendance History Logs")
        history_win.configure(bg="#eff6ff")
        
        # Load window icon if present
        if os.path.exists("icon.ico"):
            try:
                history_win.iconbitmap("icon.ico")
            except Exception:
                pass
        
        # Position modal relative to main parent window
        width, height = 900, 560
        p_x = self.winfo_x()
        p_y = self.winfo_y()
        p_w = self.winfo_width()
        p_h = self.winfo_height()
        x = p_x + (p_w - width) // 2
        y = p_y + (p_h - height) // 2
        history_win.geometry(f"{width}x{height}+{x}+{y}")
        history_win.minsize(800, 460)
        
        # Lock interactions onto the modal until it is closed
        history_win.transient(self)
        history_win.grab_set()
        
        # 1. Header Area inside modal
        modal_header = ttk.Frame(history_win, style="Main.TFrame")
        modal_header.pack(fill="x", padx=20, pady=(20, 5))
        
        lbl_title = ttk.Label(modal_header, text="Attendance Log History", style="Header.TLabel")
        lbl_title.pack(anchor="w")
        lbl_subtitle = ttk.Label(modal_header, text="Click a date on the left to show attendance details. Use top filters to narrow down results.", style="Subheader.TLabel")
        lbl_subtitle.pack(anchor="w")

        # 2. Main content container (split layout)
        content_frame = ttk.Frame(history_win, style="Main.TFrame")
        content_frame.pack(fill="both", expand=True, padx=20, pady=(10, 5))

        # 2A. LEFT PANEL: Date selection list
        left_panel = tk.Frame(content_frame, bg="#ffffff", highlightbackground="#bfdbfe", highlightthickness=1, bd=0)
        left_panel.pack(side="left", fill="y", padx=(0, 10))
        
        # Top Accent Bar for Left Panel Card
        left_accent = tk.Frame(left_panel, bg="#64748b", height=3)
        left_accent.pack(fill="x", side="top")
        
        lbl_left_title = tk.Label(
            left_panel, 
            text="Filter by Date", 
            bg="#eff6ff", 
            fg="#1e3a8a", 
            font=("Segoe UI", 9, "bold"),
            pady=8,
            bd=0,
            highlightbackground="#bfdbfe",
            highlightthickness=1
        )
        lbl_left_title.pack(fill="x")
        
        date_scroll = tk.Scrollbar(
            left_panel, 
            orient="vertical", 
            command=None,  # Configured after Treeview instantiation
            bg="#bfdbfe",
            troughcolor="#eff6ff",
            activebackground="#3b82f6",
            bd=0,
            width=11,
            highlightthickness=0
        )
        date_scroll.pack(side="right", fill="y", padx=(2, 0))
        
        date_tree = ttk.Treeview(
            left_panel,
            columns=("Date",),
            show="headings",
            yscrollcommand=date_scroll.set,
            style="Treeview",
            selectmode="browse",
            height=14
        )
        date_scroll.config(command=date_tree.yview)
        date_tree.heading("Date", text="Select Date Log")
        date_tree.column("Date", width=140, anchor="center")
        date_tree.pack(fill="both", expand=True)

        # 2B. RIGHT PANEL: Attendance table & filters for selected date
        right_panel = tk.Frame(content_frame, bg="#ffffff", highlightbackground="#bfdbfe", highlightthickness=1, bd=0)
        right_panel.pack(side="right", fill="both", expand=True)
        
        # Top Accent Bar for Right Panel Card
        right_accent = tk.Frame(right_panel, bg="#3b82f6", height=3)
        right_accent.pack(fill="x", side="top")

        # Filters Bar inside Right Panel
        filter_bar = tk.Frame(right_panel, bg="#eff6ff", highlightbackground="#bfdbfe", highlightthickness=1, bd=0)
        filter_bar.pack(fill="x", padx=0, pady=(0, 10))
        
        # Group Dropdown Filter
        tk.Label(
            filter_bar, 
            text="Group:", 
            bg="#eff6ff", 
            fg="#1e3a8a", 
            font=("Segoe UI", 9, "bold")
        ).pack(side="left", padx=(10, 5), pady=8)
        
        group_filter_var = tk.StringVar(value="All Groups")
        groups_list = ["All Groups"] + list(STUDENT_GROUPS.keys())
        group_cb = ttk.Combobox(
            filter_bar, 
            textvariable=group_filter_var, 
            values=groups_list, 
            state="readonly", 
            width=12,
            font=("Segoe UI", 9)
        )
        group_cb.pack(side="left", padx=(0, 10))

        # Status Dropdown Filter
        tk.Label(
            filter_bar, 
            text="Status:", 
            bg="#eff6ff", 
            fg="#1e3a8a", 
            font=("Segoe UI", 9, "bold")
        ).pack(side="left", padx=(5, 5), pady=8)
        
        status_filter_var = tk.StringVar(value="All Statuses")
        status_list = ["All Statuses", "Present", "Absent"]
        status_cb = ttk.Combobox(
            filter_bar, 
            textvariable=status_filter_var, 
            values=status_list, 
            state="readonly", 
            width=11,
            font=("Segoe UI", 9)
        )
        status_cb.pack(side="left", padx=(0, 10))
        
        # Search String Entry
        tk.Label(
            filter_bar, 
            text="Search:", 
            bg="#eff6ff", 
            fg="#1e3a8a", 
            font=("Segoe UI", 9, "bold")
        ).pack(side="left", padx=(5, 5), pady=8)
        
        search_var = tk.StringVar()
        search_entry = ttk.Entry(filter_bar, textvariable=search_var, width=15, font=("Segoe UI", 9))
        search_entry.pack(side="left", fill="x", expand=True, padx=(0, 10))
        
        # Table Log Card Frame (Treeview + Scrollbar)
        table_card = tk.Frame(right_panel, bg="#ffffff", bd=0)
        table_card.pack(fill="both", expand=True, padx=10, pady=(0, 5))
        
        tree_scroll = tk.Scrollbar(
            table_card, 
            orient="vertical", 
            command=None,  # Configured after Treeview instantiation
            bg="#bfdbfe",
            troughcolor="#eff6ff",
            activebackground="#3b82f6",
            bd=0,
            width=11,
            highlightthickness=0
        )
        tree_scroll.pack(side="right", fill="y", padx=(2, 0))
        
        columns = ("Date", "Group", "Reg No", "Student Name", "Status")
        tree = ttk.Treeview(
            table_card, 
            columns=columns, 
            show="headings", 
            yscrollcommand=tree_scroll.set, 
            style="Treeview"
        )
        tree_scroll.config(command=tree.yview)
        
        # Bind Column Headers
        tree.heading("Date", text="Date")
        tree.heading("Group", text="Group Class")
        tree.heading("Reg No", text="Reg No")
        tree.heading("Student Name", text="Student Name")
        tree.heading("Status", text="Status")
        
        # Column Sizes & Alignments
        tree.column("Date", width=95, anchor="center")
        tree.column("Group", width=110, anchor="center")
        tree.column("Reg No", width=100, anchor="center")
        tree.column("Student Name", width=180, anchor="w")
        tree.column("Status", width=95, anchor="center")
        
        tree.pack(fill="both", expand=True)

        # Summary counts bar at the bottom of Right Panel (pills styling)
        stats_frame = tk.Frame(right_panel, bg="#ffffff", pady=8)
        stats_frame.pack(fill="x", side="bottom", padx=10, pady=(0, 5))
        
        lbl_total = tk.Label(
            stats_frame, 
            text="Total: 0", 
            font=("Segoe UI", 9, "bold"), 
            bg="#f1f5f9", 
            fg="#334155", 
            padx=12, 
            pady=4
        )
        lbl_total.pack(side="left", padx=5)
        
        lbl_present = tk.Label(
            stats_frame, 
            text="Present: 0", 
            font=("Segoe UI", 9, "bold"), 
            bg="#e0f2fe", 
            fg="#0369a1", 
            padx=12, 
            pady=4
        )
        lbl_present.pack(side="left", padx=5)
        
        lbl_absent = tk.Label(
            stats_frame, 
            text="Absent: 0", 
            font=("Segoe UI", 9, "bold"), 
            bg="#fee2e2", 
            fg="#991b1b", 
            padx=12, 
            pady=4
        )
        lbl_absent.pack(side="left", padx=5)

        # 3. Helper Function: Load and Filter CSV Records
        def load_history_records(*args):
            # Clear current Treeview rows
            for item in tree.get_children():
                tree.delete(item)
                
            # Reset counts
            total_cnt = 0
            present_cnt = 0
            absent_cnt = 0
            
            lbl_total.config(text="Total: 0")
            lbl_present.config(text="Present: 0")
            lbl_absent.config(text="Absent: 0")
            
            if not os.path.exists(CSV_FILENAME):
                return
                
            # Get selected date from date_tree
            selected_date = "All Dates"
            selected_date_items = date_tree.selection()
            if selected_date_items:
                selected_date = date_tree.item(selected_date_items[0], "values")[0]
                
            selected_grp = group_filter_var.get()
            selected_status = status_filter_var.get()
            student_search = search_var.get().lower().strip()
            
            try:
                with open(CSV_FILENAME, mode="r", newline="", encoding="utf-8") as csvfile:
                    reader = csv.DictReader(csvfile)
                    
                    # Verify headings list (Reg No is optional for backwards compatibility)
                    expected_headers = ["Date", "Group", "Student Name", "Status"]
                    if not all(h in reader.fieldnames for h in expected_headers) if reader.fieldnames else False:
                        return
                    
                    row_index = 0
                    for row in reader:
                        # Apply Date Filtering
                        if selected_date != "All Dates" and row["Date"] != selected_date:
                            continue
                        # Apply Group Filtering
                        if selected_grp != "All Groups" and row["Group"] != selected_grp:
                            continue
                        # Apply Status Filtering
                        if selected_status != "All Statuses" and row["Status"] != selected_status:
                            continue
                        # Apply Name Filtering
                        if student_search and student_search not in row["Student Name"].lower():
                            continue
                            
                        # Zebra tag assignment
                        row_tag = "even" if row_index % 2 == 0 else "odd"
                        
                        reg_val = row.get("Reg No", "-")
                        
                        # Accumulate stats counts (using thematic blue circle indicator)
                        total_cnt += 1
                        if row["Status"] == "Present":
                            present_cnt += 1
                            status_disp = "🔵 Present"
                        else:
                            absent_cnt += 1
                            status_disp = "🔴 Absent"
                        
                        tree.insert(
                            "", 
                            "end", 
                            values=(row["Date"], row["Group"], reg_val, row["Student Name"], status_disp),
                            tags=(row_tag,)
                        )
                        row_index += 1
                
                # Update visual labels
                lbl_total.config(text=f"Total: {total_cnt}")
                lbl_present.config(text=f"Present: {present_cnt}")
                lbl_absent.config(text=f"Absent: {absent_cnt}")
                        
            except Exception as ex:
                messagebox.showerror("Error", f"Failed to retrieve CSV log database:\n{ex}", parent=history_win)

        # Helper to rebuild the left pane list of unique dates
        def load_dates_list():
            # Clear previous items
            for item in date_tree.get_children():
                date_tree.delete(item)
                
            dates = ["All Dates"]
            if os.path.exists(CSV_FILENAME):
                try:
                    with open(CSV_FILENAME, mode="r", newline="", encoding="utf-8") as csvfile:
                        reader = csv.DictReader(csvfile)
                        dates_set = set()
                        for r in reader:
                            if r.get("Date"):
                                dates_set.add(r["Date"])
                        dates.extend(sorted(list(dates_set), reverse=True))
                except Exception:
                    pass
            
            for d in dates:
                date_tree.insert("", "end", values=(d,))
                
            # Select "All Dates" (first item) initially
            children = date_tree.get_children()
            if children:
                date_tree.selection_set(children[0])

        # Config row zebra coloring
        tree.tag_configure("even", background="#ffffff")
        tree.tag_configure("odd", background="#eff6ff")
        
        # Register Filter Change Listeners
        date_tree.bind("<<TreeviewSelect>>", load_history_records)
        group_cb.bind("<<ComboboxSelected>>", load_history_records)
        status_cb.bind("<<ComboboxSelected>>", load_history_records)
        search_var.trace_add("write", load_history_records)
        
        # Populate dates initially and auto-trigger selection
        load_dates_list()
        
        # 5. Delete Selection Helper
        def delete_selected_logs():
            selected_rows = tree.selection()
            if not selected_rows:
                messagebox.showwarning("No Row Selected", "Please click on a record in the table first.", parent=history_win)
                return
                
            confirm = messagebox.askyesno(
                "Delete Selection", 
                f"Are you sure you want to permanently delete {len(selected_rows)} selected record(s)?",
                parent=history_win
            )
            if not confirm:
                return
                
            # Collect data for entries to delete
            rows_to_delete = set()
            for row_id in selected_rows:
                vals = tree.item(row_id, "values")
                if vals:
                    # format: (Date, Group, Reg No, Student Name, Status)
                    # Strip emoji status indicators to match raw CSV data
                    clean_status = "Present" if "Present" in vals[4] else "Absent"
                    rows_to_delete.add((vals[0], vals[1], vals[2], vals[3], clean_status))
            
            # Read CSV, filtering out selected records
            all_records = []
            if os.path.exists(CSV_FILENAME):
                try:
                    with open(CSV_FILENAME, mode="r", newline="", encoding="utf-8") as csvfile:
                        reader = csv.DictReader(csvfile)
                        for r in reader:
                            tup = (r["Date"], r["Group"], r.get("Reg No", "-"), r["Student Name"], r["Status"])
                            if tup not in rows_to_delete:
                                all_records.append(r)
                except Exception as ex:
                    messagebox.showerror("Error Reading File", f"Could not read from local log history:\n{ex}", parent=history_win)
                    return
            
            # Rewrite filtered rows to CSV
            try:
                with open(CSV_FILENAME, mode="w", newline="", encoding="utf-8") as csvfile:
                    fieldnames = ["Date", "Group", "Reg No", "Student Name", "Status"]
                    writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
                    writer.writeheader()
                    for r in all_records:
                        writer.writerow(r)
                
                # Remember previously selected date
                selected_date = "All Dates"
                selected_date_items = date_tree.selection()
                if selected_date_items:
                    selected_date = date_tree.item(selected_date_items[0], "values")[0]
                
                # Reload dates log pane
                load_dates_list()
                
                # Re-select the previously selected date log if still present
                found_and_selected = False
                for item in date_tree.get_children():
                    val = date_tree.item(item, "values")[0]
                    if val == selected_date:
                        date_tree.selection_set(item)
                        found_and_selected = True
                        break
                if not found_and_selected:
                    children = date_tree.get_children()
                    if children:
                        date_tree.selection_set(children[0])
                        
                # Refresh UI view
                load_history_records()
                messagebox.showinfo("Deleted", f"Successfully removed {len(rows_to_delete)} row(s) from logs.", parent=history_win)
            except Exception as ex:
                messagebox.showerror("Error Saving File", f"Could not edit the CSV file:\n{ex}", parent=history_win)

        # 6. Clear All logs
        def clear_all_database():
            if not os.path.exists(CSV_FILENAME):
                messagebox.showinfo("Clean Database", "No history file has been created yet.", parent=history_win)
                return
                
            confirm = messagebox.askyesno(
                "Clear History Database", 
                "Caution! This will permanently delete ALL saved logs. Do you want to proceed?",
                parent=history_win
            )
            if not confirm:
                return
                
            try:
                os.remove(CSV_FILENAME)
                load_dates_list()
                load_history_records()
                messagebox.showinfo("Reset Complete", "All local history has been cleared.", parent=history_win)
            except Exception as ex:
                messagebox.showerror("Error Cleaning File", f"Failed to delete the file:\n{ex}", parent=history_win)

        # 7. Modal Bottom Action buttons
        modal_footer = ttk.Frame(history_win, style="Main.TFrame")
        modal_footer.pack(fill="x", side="bottom", padx=20, pady=15)
        
        btn_close = SecondaryButton(modal_footer, text="Close", command=history_win.destroy)
        btn_close.pack(side="left")
        
        btn_clear_all = ModernButton(
            modal_footer, 
            text="Clear All Logs", 
            command=clear_all_database, 
            bg_color="#dc2626", 
            hover_bg="#b91c1c"
        )
        btn_clear_all.pack(side="right", padx=(10, 0))
        
        btn_del_selected = ModernButton(
            modal_footer, 
            text="Delete Selected", 
            command=delete_selected_logs, 
            bg_color="#f97316", 
            hover_bg="#ea580c"
        )
        btn_del_selected.pack(side="right")


# ---------------------------------------------------------
# Application Entry Point
# ---------------------------------------------------------
if __name__ == "__main__":
    # Create app frame instance
    app = AttendanceApp()
    # Main Tkinter loop execution
    app.mainloop()
