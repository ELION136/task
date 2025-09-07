import tkinter as tk
from tkinter import ttk, messagebox, font, filedialog
import json
import os
from datetime import datetime, timedelta
import uuid
import webbrowser
from enum import Enum
import threading
import time

class TaskPriority(Enum):
    """Enum para definir prioridades de tareas"""
    LOW = ("🔵", "Baja", "#3498db")
    MEDIUM = ("🟡", "Media", "#f39c12") 
    HIGH = ("🔴", "Alta", "#e74c3c")
    URGENT = ("🚨", "Urgente", "#8e44ad")

class TaskCategory(Enum):
    """Enum para categorías académicas"""
    ESTUDIOS = ("📚", "Estudios", "#2ecc71")
    EXAMENES = ("📝", "Exámenes", "#e74c3c")
    PROYECTOS = ("💼", "Proyectos", "#3498db")
    TRABAJOS = ("📄", "Trabajos", "#f39c12")
    INVESTIGACION = ("🔬", "Investigación", "#9b59b6")
    PERSONAL = ("👤", "Personal", "#95a5a6")
    DEPORTES = ("⚽", "Deportes", "#27ae60")
    EVENTOS = ("🎉", "Eventos", "#e67e22")

class NotificationManager:
    """Gestor de notificaciones y recordatorios"""
    
    def __init__(self, app):
        self.app = app
        self.running = True
        self.check_interval = 60  # Revisar cada minuto
        self.thread = None
        
    def start(self):
        """Iniciar el hilo de notificaciones"""
        if self.thread is None or not self.thread.is_alive():
            self.thread = threading.Thread(target=self._check_notifications, daemon=True)
            self.thread.start()
    
    def stop(self):
        """Detener las notificaciones"""
        self.running = False
    
    def _check_notifications(self):
        """Revisar y mostrar notificaciones en segundo plano"""
        while self.running:
            try:
                now = datetime.now()
                for task in self.app.task_manager.tasks:
                    if not task['completed'] and task.get('due_date'):
                        due_date = datetime.fromisoformat(task['due_date'])
                        time_diff = due_date - now
                        
                        # Notificar si falta menos de 1 hora y no se ha notificado
                        if 0 <= time_diff.total_seconds() <= 3600 and not task.get('notified'):
                            self._show_notification(task)
                            task['notified'] = True
                            self.app.task_manager.save_tasks()
                
                time.sleep(self.check_interval)
            except Exception as e:
                print(f"Error en notificaciones: {e}")
                time.sleep(self.check_interval)
    
    def _show_notification(self, task):
        """Mostrar notificación de tarea próxima a vencer"""
        try:
            # Programar la notificación en el hilo principal
            self.app.root.after(0, lambda: messagebox.showwarning(
                "⏰ Recordatorio de Tarea",
                f"La tarea '{task['description']}' vence pronto!\n\n"
                f"Fecha límite: {datetime.fromisoformat(task['due_date']).strftime('%d/%m/%Y %H:%M')}\n"
                f"Prioridad: {TaskPriority[task.get('priority', 'MEDIUM')].value[1]}"
            ))
        except:
            pass

class TaskManager:
    """Clase avanzada para manejar las operaciones de las tareas"""
    
    def __init__(self, filename="university_tasks.json"):
        self.filename = filename
        self.tasks = []
        self.subjects = set()
        self.load_tasks()
    
    def load_tasks(self):
        """Cargar tareas desde el archivo JSON"""
        try:
            if os.path.exists(self.filename):
                with open(self.filename, 'r', encoding='utf-8') as file:
                    data = json.load(file)
                    self.tasks = data.get('tasks', [])
                    self.subjects = set(data.get('subjects', []))
                    
                    # Migrar tareas antiguas al nuevo formato
                    for task in self.tasks:
                        if 'priority' not in task:
                            task['priority'] = 'MEDIUM'
                        if 'category' not in task:
                            task['category'] = 'ESTUDIOS'
                        if 'subject' not in task:
                            task['subject'] = ''
                        if 'notes' not in task:
                            task['notes'] = ''
                        if 'estimated_time' not in task:
                            task['estimated_time'] = 0
        except Exception as e:
            print(f"Error al cargar tareas: {e}")
            self.tasks = []
            self.subjects = set()
    
    def save_tasks(self):
        """Guardar tareas en el archivo JSON"""
        try:
            data = {
                'tasks': self.tasks,
                'subjects': list(self.subjects),
                'last_saved': datetime.now().isoformat(),
                'version': '2.0'
            }
            with open(self.filename, 'w', encoding='utf-8') as file:
                json.dump(data, file, ensure_ascii=False, indent=2)
        except Exception as e:
            print(f"Error al guardar tareas: {e}")
    
    def add_task(self, description, priority='MEDIUM', category='ESTUDIOS', 
                 subject='', due_date=None, notes='', estimated_time=0):
        """Agregar una nueva tarea con información completa"""
        if description.strip():
            task = {
                'id': str(uuid.uuid4()),
                'description': description.strip(),
                'completed': False,
                'priority': priority,
                'category': category,
                'subject': subject.strip(),
                'due_date': due_date.isoformat() if due_date else None,
                'notes': notes.strip(),
                'estimated_time': estimated_time,
                'created_at': datetime.now().isoformat(),
                'completed_at': None,
                'notified': False
            }
            self.tasks.append(task)
            if subject.strip():
                self.subjects.add(subject.strip())
            self.save_tasks()
            return task
        return None
    
    def toggle_task(self, task_id):
        """Alternar el estado completado/pendiente de una tarea"""
        for task in self.tasks:
            if task['id'] == task_id:
                task['completed'] = not task['completed']
                task['completed_at'] = datetime.now().isoformat() if task['completed'] else None
                self.save_tasks()
                return task
        return None
    
    def update_task(self, task_id, **kwargs):
        """Actualizar una tarea existente"""
        for task in self.tasks:
            if task['id'] == task_id:
                for key, value in kwargs.items():
                    if key in task:
                        task[key] = value
                if 'subject' in kwargs and kwargs['subject'].strip():
                    self.subjects.add(kwargs['subject'].strip())
                self.save_tasks()
                return task
        return None
    
    def delete_task(self, task_id):
        """Eliminar una tarea"""
        self.tasks = [task for task in self.tasks if task['id'] != task_id]
        self.save_tasks()
    
    def get_filtered_tasks(self, search_term="", category_filter=None, 
                          priority_filter=None, subject_filter=None, 
                          show_completed=True, sort_by="created"):
        """Obtener tareas filtradas y ordenadas"""
        filtered_tasks = self.tasks.copy()
        
        # Filtrar por término de búsqueda
        if search_term:
            search_term = search_term.lower()
            filtered_tasks = [task for task in filtered_tasks 
                            if search_term in task['description'].lower() or
                               search_term in task.get('subject', '').lower() or
                               search_term in task.get('notes', '').lower()]
        
        # Filtrar por categoría
        if category_filter and category_filter != "TODAS":
            filtered_tasks = [task for task in filtered_tasks 
                            if task.get('category') == category_filter]
        
        # Filtrar por prioridad
        if priority_filter and priority_filter != "TODAS":
            filtered_tasks = [task for task in filtered_tasks 
                            if task.get('priority') == priority_filter]
        
        # Filtrar por materia
        if subject_filter and subject_filter != "TODAS":
            filtered_tasks = [task for task in filtered_tasks 
                            if task.get('subject') == subject_filter]
        
        # Filtrar completadas
        if not show_completed:
            filtered_tasks = [task for task in filtered_tasks if not task['completed']]
        
        # Ordenar
        if sort_by == "priority":
            priority_order = {'URGENT': 0, 'HIGH': 1, 'MEDIUM': 2, 'LOW': 3}
            filtered_tasks.sort(key=lambda x: priority_order.get(x.get('priority', 'MEDIUM'), 2))
        elif sort_by == "due_date":
            filtered_tasks.sort(key=lambda x: x.get('due_date') or '9999-12-31')
        elif sort_by == "category":
            filtered_tasks.sort(key=lambda x: x.get('category', 'ESTUDIOS'))
        else:  # created (default)
            filtered_tasks.sort(key=lambda x: x.get('created_at', ''), reverse=True)
        
        return filtered_tasks
    
    def get_overdue_tasks(self):
        """Obtener tareas vencidas"""
        now = datetime.now()
        overdue = []
        for task in self.tasks:
            if not task['completed'] and task.get('due_date'):
                due_date = datetime.fromisoformat(task['due_date'])
                if due_date < now:
                    overdue.append(task)
        return overdue
    
    def get_upcoming_tasks(self, days=7):
        """Obtener tareas próximas a vencer"""
        now = datetime.now()
        future = now + timedelta(days=days)
        upcoming = []
        for task in self.tasks:
            if not task['completed'] and task.get('due_date'):
                due_date = datetime.fromisoformat(task['due_date'])
                if now <= due_date <= future:
                    upcoming.append(task)
        return upcoming
    
    def export_to_json(self, filename):
        """Exportar tareas a archivo JSON"""
        try:
            with open(filename, 'w', encoding='utf-8') as file:
                json.dump({
                    'tasks': self.tasks,
                    'subjects': list(self.subjects),
                    'exported_at': datetime.now().isoformat()
                }, file, ensure_ascii=False, indent=2)
            return True
        except Exception as e:
            print(f"Error al exportar: {e}")
            return False
    
    def import_from_json(self, filename):
        """Importar tareas desde archivo JSON"""
        try:
            with open(filename, 'r', encoding='utf-8') as file:
                data = json.load(file)
                imported_tasks = data.get('tasks', [])
                imported_subjects = data.get('subjects', [])
                
                # Generar nuevos IDs para evitar conflictos
                for task in imported_tasks:
                    task['id'] = str(uuid.uuid4())
                
                self.tasks.extend(imported_tasks)
                self.subjects.update(imported_subjects)
                self.save_tasks()
                return len(imported_tasks)
        except Exception as e:
            print(f"Error al importar: {e}")
            return 0

class TaskDialog:
    """Diálogo avanzado para agregar/editar tareas"""
    
    def __init__(self, parent, task=None, subjects=None):
        self.parent = parent
        self.task = task
        self.subjects = subjects or []
        self.result = None
        
        # Crear ventana modal
        self.dialog = tk.Toplevel(parent)
        self.dialog.title("Nueva Tarea" if task is None else "Editar Tarea")
        self.dialog.geometry("600x700")
        self.dialog.resizable(False, False)
        self.dialog.grab_set()  # Modal
        self.dialog.focus_set()
        
        # Centrar ventana
        self.dialog.transient(parent)
        
        self.create_widgets()
        self.populate_fields()
        
        # Esperar hasta que se cierre el diálogo
        self.dialog.wait_window()
    
    def create_widgets(self):
        """Crear widgets del diálogo"""
        main_frame = ttk.Frame(self.dialog, padding="20")
        main_frame.pack(fill='both', expand=True)
        
        # Descripción
        ttk.Label(main_frame, text="Descripción de la tarea:", font=('Helvetica', 10, 'bold')).pack(anchor='w', pady=(0, 5))
        self.description_var = tk.StringVar()
        self.description_entry = ttk.Entry(main_frame, textvariable=self.description_var, font=('Helvetica', 10))
        self.description_entry.pack(fill='x', pady=(0, 15))
        
        # Frame para prioridad y categoría
        priority_category_frame = ttk.Frame(main_frame)
        priority_category_frame.pack(fill='x', pady=(0, 15))
        
        # Prioridad
        ttk.Label(priority_category_frame, text="Prioridad:", font=('Helvetica', 10, 'bold')).pack(side='left')
        self.priority_var = tk.StringVar(value='MEDIUM')
        priority_combo = ttk.Combobox(priority_category_frame, textvariable=self.priority_var, 
                                     values=[p.name for p in TaskPriority], state='readonly', width=12)
        priority_combo.pack(side='left', padx=(10, 20))
        
        # Categoría
        ttk.Label(priority_category_frame, text="Categoría:", font=('Helvetica', 10, 'bold')).pack(side='left')
        self.category_var = tk.StringVar(value='ESTUDIOS')
        category_combo = ttk.Combobox(priority_category_frame, textvariable=self.category_var,
                                     values=[c.name for c in TaskCategory], state='readonly', width=15)
        category_combo.pack(side='left', padx=(10, 0))
        
        # Materia
        ttk.Label(main_frame, text="Materia/Asignatura:", font=('Helvetica', 10, 'bold')).pack(anchor='w', pady=(0, 5))
        self.subject_var = tk.StringVar()
        subject_combo = ttk.Combobox(main_frame, textvariable=self.subject_var, values=self.subjects)
        subject_combo.pack(fill='x', pady=(0, 15))
        
        # Fecha límite
        date_frame = ttk.Frame(main_frame)
        date_frame.pack(fill='x', pady=(0, 15))
        
        self.has_due_date = tk.BooleanVar()
        due_date_check = ttk.Checkbutton(date_frame, text="Tiene fecha límite", 
                                        variable=self.has_due_date,
                                        command=self.toggle_due_date)
        due_date_check.pack(anchor='w')
        
        self.due_date_frame = ttk.Frame(date_frame)
        self.due_date_frame.pack(fill='x', pady=(10, 0))
        
        ttk.Label(self.due_date_frame, text="Fecha:").pack(side='left')
        self.date_var = tk.StringVar()
        self.date_entry = ttk.Entry(self.due_date_frame, textvariable=self.date_var, width=12)
        self.date_entry.pack(side='left', padx=(10, 20))
        
        ttk.Label(self.due_date_frame, text="Hora:").pack(side='left')
        self.time_var = tk.StringVar(value="23:59")
        self.time_entry = ttk.Entry(self.due_date_frame, textvariable=self.time_var, width=8)
        self.time_entry.pack(side='left', padx=(10, 0))
        
        # Tiempo estimado
        time_frame = ttk.Frame(main_frame)
        time_frame.pack(fill='x', pady=(0, 15))
        
        ttk.Label(time_frame, text="Tiempo estimado (minutos):", font=('Helvetica', 10, 'bold')).pack(side='left')
        self.estimated_time_var = tk.StringVar(value="60")
        time_spin = ttk.Spinbox(time_frame, from_=0, to=1440, textvariable=self.estimated_time_var, width=10)
        time_spin.pack(side='left', padx=(10, 0))
        
        # Notas
        ttk.Label(main_frame, text="Notas adicionales:", font=('Helvetica', 10, 'bold')).pack(anchor='w', pady=(0, 5))
        notes_frame = ttk.Frame(main_frame)
        notes_frame.pack(fill='both', expand=True, pady=(0, 20))
        
        self.notes_text = tk.Text(notes_frame, height=6, wrap='word', font=('Helvetica', 9))
        notes_scrollbar = ttk.Scrollbar(notes_frame, orient='vertical', command=self.notes_text.yview)
        self.notes_text.configure(yscrollcommand=notes_scrollbar.set)
        
        self.notes_text.pack(side='left', fill='both', expand=True)
        notes_scrollbar.pack(side='right', fill='y')
        
        # Botones
        button_frame = ttk.Frame(main_frame)
        button_frame.pack(fill='x', pady=(20, 0))
        
        ttk.Button(button_frame, text="Cancelar", command=self.cancel).pack(side='right', padx=(10, 0))
        ttk.Button(button_frame, text="Guardar", command=self.save).pack(side='right')
        
        # Configurar estado inicial
        self.toggle_due_date()
        
        # Focus en descripción
        self.description_entry.focus_set()
    
    def toggle_due_date(self):
        """Habilitar/deshabilitar campos de fecha"""
        if self.has_due_date.get():
            for widget in self.due_date_frame.winfo_children():
                widget.configure(state='normal')
            # Poner fecha de hoy por defecto
            self.date_var.set(datetime.now().strftime("%Y-%m-%d"))
        else:
            for widget in self.due_date_frame.winfo_children():
                if isinstance(widget, ttk.Entry):
                    widget.configure(state='disabled')
    
    def populate_fields(self):
        """Llenar campos si estamos editando"""
        if self.task:
            self.description_var.set(self.task.get('description', ''))
            self.priority_var.set(self.task.get('priority', 'MEDIUM'))
            self.category_var.set(self.task.get('category', 'ESTUDIOS'))
            self.subject_var.set(self.task.get('subject', ''))
            self.estimated_time_var.set(str(self.task.get('estimated_time', 60)))
            self.notes_text.insert('1.0', self.task.get('notes', ''))
            
            if self.task.get('due_date'):
                self.has_due_date.set(True)
                due_datetime = datetime.fromisoformat(self.task['due_date'])
                self.date_var.set(due_datetime.strftime("%Y-%m-%d"))
                self.time_var.set(due_datetime.strftime("%H:%M"))
                self.toggle_due_date()
    
    def save(self):
        """Guardar la tarea"""
        if not self.description_var.get().strip():
            messagebox.showerror("Error", "La descripción es obligatoria")
            return
        
        # Procesar fecha límite
        due_date = None
        if self.has_due_date.get():
            try:
                date_str = self.date_var.get()
                time_str = self.time_var.get()
                due_date = datetime.strptime(f"{date_str} {time_str}", "%Y-%m-%d %H:%M")
            except ValueError:
                messagebox.showerror("Error", "Formato de fecha/hora inválido")
                return
        
        # Validar tiempo estimado
        try:
            estimated_time = int(self.estimated_time_var.get())
        except ValueError:
            estimated_time = 60
        
        self.result = {
            'description': self.description_var.get().strip(),
            'priority': self.priority_var.get(),
            'category': self.category_var.get(),
            'subject': self.subject_var.get().strip(),
            'due_date': due_date,
            'notes': self.notes_text.get('1.0', 'end-1c').strip(),
            'estimated_time': estimated_time
        }
        
        self.dialog.destroy()
    
    def cancel(self):
        """Cancelar diálogo"""
        self.result = None
        self.dialog.destroy()

class UniversityTodoApp:
    """Aplicación principal avanzada para universitarios"""
    
    def __init__(self, root):
        self.root = root
        self.task_manager = TaskManager()
        self.notification_manager = NotificationManager(self)
        self.current_filters = {
            'category': None,
            'priority': None,
            'subject': None,
            'show_completed': True,
            'sort_by': 'created'
        }
        
        self.setup_window()
        self.setup_styles()
        self.create_widgets()
        self.create_menu()
        self.refresh_task_list()
        self.update_dashboard()
        
        # Iniciar notificaciones
        self.notification_manager.start()
        
        # Configurar auto-guardado cada 5 minutos
        self.auto_save()
    
    def setup_window(self):
        """Configurar la ventana principal"""
        self.root.title("🎓 Sistema de Gestión de Tareas Universitario v2.0")
        self.root.geometry("1200x800")
        self.root.minsize(1000, 600)
        
        # Configurar el grid principal
        self.root.grid_columnconfigure(0, weight=1)
        self.root.grid_rowconfigure(0, weight=1)
        
        # Colores del tema universitario
        self.colors = {
            'primary': '#2c3e50',
            'secondary': '#3498db', 
            'accent': '#e74c3c',
            'success': '#27ae60',
            'warning': '#f39c12',
            'info': '#17a2b8',
            'light': '#f8f9fa',
            'dark': '#343a40',
            'background': '#ffffff',
            'sidebar': '#f1f3f4'
        }
        
        self.root.configure(bg=self.colors['background'])
    
    def setup_styles(self):
        """Configurar estilos avanzados"""
        style = ttk.Style()
        style.theme_use('clam')
        
        # Fuentes
        self.fonts = {
            'title': font.Font(family="Segoe UI", size=18, weight="bold"),
            'subtitle': font.Font(family="Segoe UI", size=14, weight="bold"),
            'heading': font.Font(family="Segoe UI", size=12, weight="bold"),
            'body': font.Font(family="Segoe UI", size=10),
            'small': font.Font(family="Segoe UI", size=9),
            'mono': font.Font(family="Consolas", size=9)
        }
        
        # Estilos personalizados
        style.configure('Title.TLabel', font=self.fonts['title'], foreground=self.colors['primary'])
        style.configure('Subtitle.TLabel', font=self.fonts['subtitle'], foreground=self.colors['secondary'])
        style.configure('Heading.TLabel', font=self.fonts['heading'], foreground=self.colors['dark'])
        style.configure('Accent.TButton', foreground='white', background=self.colors['accent'])
        style.configure('Success.TButton', foreground='white', background=self.colors['success'])
    
    def create_menu(self):
        """Crear barra de menú"""
        menubar = tk.Menu(self.root)
        self.root.config(menu=menubar)
        
        # Menú Archivo
        file_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="Archivo", menu=file_menu)
        file_menu.add_command(label="📤 Exportar Tareas...", command=self.export_tasks)
        file_menu.add_command(label="📥 Importar Tareas...", command=self.import_tasks)
        file_menu.add_separator()
        file_menu.add_command(label="🔄 Copia de Seguridad", command=self.backup_tasks)
        file_menu.add_separator()
        file_menu.add_command(label="❌ Salir", command=self.quit_app)
        
        # Menú Ver
        view_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="Ver", menu=view_menu)
        view_menu.add_command(label="📊 Panel de Control", command=self.show_dashboard)
        view_menu.add_command(label="📈 Estadísticas", command=self.show_statistics)
        view_menu.add_command(label="⏰ Tareas Vencidas", command=self.show_overdue_tasks)
        view_menu.add_command(label="📅 Próximas Tareas", command=self.show_upcoming_tasks)
        
        # Menú Herramientas
        tools_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="Herramientas", menu=tools_menu)
        tools_menu.add_command(label="🧹 Limpiar Completadas", command=self.clean_completed_tasks)
        tools_menu.add_command(label="📚 Gestionar Materias", command=self.manage_subjects)
        tools_menu.add_command(label="⚙️ Configuración", command=self.show_settings)
        
        # Menú Ayuda
        help_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="Ayuda", menu=help_menu)
        help_menu.add_command(label="📖 Guía de Uso", command=self.show_help)
        help_menu.add_command(label="ℹ️ Acerca de", command=self.show_about)
    
    def create_widgets(self):
        """Crear interfaz principal"""
        # Crear notebook para pestañas
        self.notebook = ttk.Notebook(self.root)
        self.notebook.pack(fill='both', expand=True, padx=5, pady=5)
        
        # Pestaña principal - Lista de Tareas
        self.main_tab = ttk.Frame(self.notebook)
        self.notebook.add(self.main_tab, text="📝 Lista de Tareas")
        self.create_main_tab()
        
        # Pestaña Dashboard
        self.dashboard_tab = ttk.Frame(self.notebook)
        self.notebook.add(self.dashboard_tab, text="📊 Dashboard")
        self.create_dashboard_tab()
        
        # Pestaña Calendario
        self.calendar_tab = ttk.Frame(self.notebook)
        self.notebook.add(self.calendar_tab, text="📅 Calendario")
        self.create_calendar_tab()
        
        # Pestaña Estadísticas
        self.stats_tab = ttk.Frame(self.notebook)
        self.notebook.add(self.stats_tab, text="📈 Estadísticas")
        self.create_stats_tab()
    
    def create_main_tab(self):
        """Crear la pestaña principal con lista de tareas"""
        # Frame izquierdo - Controles
        left_frame = ttk.Frame(self.main_tab)
        left_frame.pack(side='left', fill='y', padx=(10, 5), pady=10)
        
        # Título
        ttk.Label(left_frame, text="🎓 Gestor de Tareas", style='Title.TLabel').pack(pady=(0, 20))
        
        # Botón agregar tarea
        add_btn = tk.Button(left_frame, text="➕ Nueva Tarea", 
                           command=self.add_task_dialog,
                           font=self.fonts['heading'],
                           bg=self.colors['success'], fg='white',
                           relief='flat', padx=20, pady=10,
                           cursor='hand2', width=20)
        add_btn.pack(pady=(0, 20), fill='x')
        
        # Filtros
        filters_frame = ttk.LabelFrame(left_frame, text="🔍 Filtros", padding="10")
        filters_frame.pack(fill='x', pady=(0, 20))
        
        # Búsqueda
        ttk.Label(filters_frame, text="Buscar:", font=self.fonts['body']).pack(anchor='w')
        self.search_var = tk.StringVar()
        search_entry = ttk.Entry(filters_frame, textvariable=self.search_var, font=self.fonts['body'])
        search_entry.pack(fill='x', pady=(5, 10))
        self.search_var.trace('w', lambda *args: self.refresh_task_list())
        
        # Filtro por categoría
        ttk.Label(filters_frame, text="Categoría:", font=self.fonts['body']).pack(anchor='w')
        self.category_filter_var = tk.StringVar(value="TODAS")
        category_values = ["TODAS"] + [c.name for c in TaskCategory]
        category_combo = ttk.Combobox(filters_frame, textvariable=self.category_filter_var,
                                     values=category_values, state='readonly')
        category_combo.pack(fill='x', pady=(5, 10))
        category_combo.bind('<<ComboboxSelected>>', lambda e: self.apply_filters())
        
        # Filtro por prioridad
        ttk.Label(filters_frame, text="Prioridad:", font=self.fonts['body']).pack(anchor='w')
        self.priority_filter_var = tk.StringVar(value="TODAS")
        priority_values = ["TODAS"] + [p.name for p in TaskPriority]
        priority_combo = ttk.Combobox(filters_frame, textvariable=self.priority_filter_var,
                                     values=priority_values, state='readonly')
        priority_combo.pack(fill='x', pady=(5, 10))
        priority_combo.bind('<<ComboboxSelected>>', lambda e: self.apply_filters())
        
        # Filtro por materia
        ttk.Label(filters_frame, text="Materia:", font=self.fonts['body']).pack(anchor='w')
        self.subject_filter_var = tk.StringVar(value="TODAS")
        self.subject_combo = ttk.Combobox(filters_frame, textvariable=self.subject_filter_var,
                                         state='readonly')
        self.subject_combo.pack(fill='x', pady=(5, 10))
        self.subject_combo.bind('<<ComboboxSelected>>', lambda e: self.apply_filters())
        
        # Opciones de visualización
        view_frame = ttk.LabelFrame(left_frame, text="👁️ Visualización", padding="10")
        view_frame.pack(fill='x', pady=(0, 20))
        
        # Mostrar completadas
        self.show_completed_var = tk.BooleanVar(value=True)
        completed_check = ttk.Checkbutton(view_frame, text="Mostrar completadas",
                                         variable=self.show_completed_var,
                                         command=self.apply_filters)
        completed_check.pack(anchor='w', pady=2)
        
        # Ordenar por
        ttk.Label(view_frame, text="Ordenar por:", font=self.fonts['body']).pack(anchor='w', pady=(10, 0))
        self.sort_var = tk.StringVar(value="created")
        sort_combo = ttk.Combobox(view_frame, textvariable=self.sort_var,
                                 values=["created", "priority", "due_date", "category"],
                                 state='readonly')
        sort_combo.pack(fill='x', pady=5)
        sort_combo.bind('<<ComboboxSelected>>', lambda e: self.apply_filters())
        
        # Acciones rápidas
        actions_frame = ttk.LabelFrame(left_frame, text="⚡ Acciones Rápidas", padding="10")
        actions_frame.pack(fill='x')
        
        # Botones de acción
        btn_style = {'font': self.fonts['body'], 'width': 18, 'pady': 5}
        
        tk.Button(actions_frame, text="📊 Ver Dashboard", command=self.show_dashboard,
                 bg=self.colors['info'], fg='white', **btn_style).pack(pady=2, fill='x')
        
        tk.Button(actions_frame, text="⏰ Tareas Vencidas", command=self.show_overdue_tasks,
                 bg=self.colors['warning'], fg='white', **btn_style).pack(pady=2, fill='x')
        
        tk.Button(actions_frame, text="🧹 Limpiar Completadas", command=self.clean_completed_tasks,
                 bg=self.colors['secondary'], fg='white', **btn_style).pack(pady=2, fill='x')
        
        # Separador
        separator = ttk.Separator(self.main_tab, orient='vertical')
        separator.pack(side='left', fill='y', padx=5)
        
        # Frame derecho - Lista de tareas
        right_frame = ttk.Frame(self.main_tab)
        right_frame.pack(side='right', fill='both', expand=True, padx=(5, 10), pady=10)
        
        # Barra superior con información
        info_frame = ttk.Frame(right_frame)
        info_frame.pack(fill='x', pady=(0, 10))
        
        self.task_count_label = ttk.Label(info_frame, text="", font=self.fonts['body'])
        self.task_count_label.pack(side='left')
        
        # Botones de vista
        view_buttons_frame = ttk.Frame(info_frame)
        view_buttons_frame.pack(side='right')
        
        self.view_mode = tk.StringVar(value="detailed")
        ttk.Radiobutton(view_buttons_frame, text="📋 Detallada", variable=self.view_mode,
                       value="detailed", command=self.refresh_task_list).pack(side='left', padx=5)
        ttk.Radiobutton(view_buttons_frame, text="📝 Compacta", variable=self.view_mode,
                       value="compact", command=self.refresh_task_list).pack(side='left')
        
        # Lista de tareas con scroll
        self.create_task_list_widget(right_frame)
    
    def create_task_list_widget(self, parent):
        """Crear el widget de lista de tareas con scroll"""
        # Frame contenedor
        list_container = ttk.Frame(parent)
        list_container.pack(fill='both', expand=True)
        
        # Canvas y scrollbar
        self.task_canvas = tk.Canvas(list_container, bg='white', highlightthickness=0)
        task_scrollbar = ttk.Scrollbar(list_container, orient="vertical", command=self.task_canvas.yview)
        self.task_scrollable_frame = ttk.Frame(self.task_canvas)
        
        self.task_scrollable_frame.bind(
            "<Configure>",
            lambda e: self.task_canvas.configure(scrollregion=self.task_canvas.bbox("all"))
        )
        
        self.task_canvas.create_window((0, 0), window=self.task_scrollable_frame, anchor="nw")
        self.task_canvas.configure(yscrollcommand=task_scrollbar.set)
        
        self.task_canvas.pack(side="left", fill="both", expand=True)
        task_scrollbar.pack(side="right", fill="y")
        
        # Bind scroll events
        self.task_canvas.bind("<MouseWheel>", self._on_mousewheel)
        self.task_canvas.bind("<Button-4>", self._on_mousewheel)
        self.task_canvas.bind("<Button-5>", self._on_mousewheel)
    
    def create_dashboard_tab(self):
        """Crear pestaña de dashboard"""
        # Título del dashboard
        ttk.Label(self.dashboard_tab, text="📊 Dashboard Universitario", 
                 style='Title.TLabel').pack(pady=20)
        
        # Frame principal del dashboard
        dashboard_frame = ttk.Frame(self.dashboard_tab)
        dashboard_frame.pack(fill='both', expand=True, padx=20, pady=10)
        
        # Frame superior - Métricas
        metrics_frame = ttk.Frame(dashboard_frame)
        metrics_frame.pack(fill='x', pady=(0, 20))
        
        # Crear cards de métricas
        self.create_metric_cards(metrics_frame)
        
        # Frame inferior - Gráficos y listas
        content_frame = ttk.Frame(dashboard_frame)
        content_frame.pack(fill='both', expand=True)
        
        # Panel izquierdo - Tareas urgentes
        urgent_frame = ttk.LabelFrame(content_frame, text="🚨 Tareas Urgentes", padding="10")
        urgent_frame.pack(side='left', fill='both', expand=True, padx=(0, 10))
        
        self.urgent_listbox = tk.Listbox(urgent_frame, font=self.fonts['body'], height=8)
        urgent_scroll = ttk.Scrollbar(urgent_frame, orient='vertical', command=self.urgent_listbox.yview)
        self.urgent_listbox.configure(yscrollcommand=urgent_scroll.set)
        
        self.urgent_listbox.pack(side='left', fill='both', expand=True)
        urgent_scroll.pack(side='right', fill='y')
        
        # Panel derecho - Próximas fechas
        upcoming_frame = ttk.LabelFrame(content_frame, text="📅 Próximas Fechas Límite", padding="10")
        upcoming_frame.pack(side='right', fill='both', expand=True, padx=(10, 0))
        
        self.upcoming_listbox = tk.Listbox(upcoming_frame, font=self.fonts['body'], height=8)
        upcoming_scroll = ttk.Scrollbar(upcoming_frame, orient='vertical', command=self.upcoming_listbox.yview)
        self.upcoming_listbox.configure(yscrollcommand=upcoming_scroll.set)
        
        self.upcoming_listbox.pack(side='left', fill='both', expand=True)
        upcoming_scroll.pack(side='right', fill='y')
    
    def create_metric_cards(self, parent):
        """Crear cards de métricas"""
        # Frame contenedor de cards
        cards_frame = ttk.Frame(parent)
        cards_frame.pack(fill='x')
        
        # Crear cards individuales
        self.total_tasks_card = self.create_metric_card(cards_frame, "📝", "Total Tareas", "0", self.colors['primary'])
        self.pending_tasks_card = self.create_metric_card(cards_frame, "⏳", "Pendientes", "0", self.colors['warning'])
        self.completed_tasks_card = self.create_metric_card(cards_frame, "✅", "Completadas", "0", self.colors['success'])
        self.overdue_tasks_card = self.create_metric_card(cards_frame, "⚠️", "Vencidas", "0", self.colors['accent'])
        
        # Configurar grid
        for i, card in enumerate([self.total_tasks_card, self.pending_tasks_card, 
                                 self.completed_tasks_card, self.overdue_tasks_card]):
            card.grid(row=0, column=i, padx=10, pady=10, sticky='ew')
            cards_frame.grid_columnconfigure(i, weight=1)
    
    def create_metric_card(self, parent, icon, title, value, color):
        """Crear una card de métrica individual"""
        card_frame = tk.Frame(parent, bg='white', relief='solid', borderwidth=1)
        
        # Icono
        icon_label = tk.Label(card_frame, text=icon, font=('Arial', 24), bg='white', fg=color)
        icon_label.pack(pady=(15, 5))
        
        # Valor
        value_label = tk.Label(card_frame, text=value, font=('Arial', 20, 'bold'), bg='white', fg=color)
        value_label.pack()
        
        # Título
        title_label = tk.Label(card_frame, text=title, font=self.fonts['body'], bg='white', fg='gray')
        title_label.pack(pady=(5, 15))
        
        # Guardar referencia al label del valor para actualizar
        card_frame.value_label = value_label
        
        return card_frame
    
    def create_calendar_tab(self):
        """Crear pestaña de calendario"""
        ttk.Label(self.calendar_tab, text="📅 Vista de Calendario", 
                 style='Title.TLabel').pack(pady=20)
        
        # Calendario simple
        calendar_frame = ttk.Frame(self.calendar_tab)
        calendar_frame.pack(fill='both', expand=True, padx=20, pady=10)
        
        # Mostrar tareas por fecha
        self.calendar_text = tk.Text(calendar_frame, font=self.fonts['mono'], wrap='word')
        calendar_scroll = ttk.Scrollbar(calendar_frame, orient='vertical', command=self.calendar_text.yview)
        self.calendar_text.configure(yscrollcommand=calendar_scroll.set)
        
        self.calendar_text.pack(side='left', fill='both', expand=True)
        calendar_scroll.pack(side='right', fill='y')
    
    def create_stats_tab(self):
        """Crear pestaña de estadísticas"""
        ttk.Label(self.stats_tab, text="📈 Estadísticas Detalladas", 
                 style='Title.TLabel').pack(pady=20)
        
        # Frame de estadísticas
        stats_frame = ttk.Frame(self.stats_tab)
        stats_frame.pack(fill='both', expand=True, padx=20, pady=10)
        
        # Text widget para estadísticas
        self.stats_text = tk.Text(stats_frame, font=self.fonts['body'], wrap='word')
        stats_scroll = ttk.Scrollbar(stats_frame, orient='vertical', command=self.stats_text.yview)
        self.stats_text.configure(yscrollcommand=stats_scroll.set)
        
        self.stats_text.pack(side='left', fill='both', expand=True)
        stats_scroll.pack(side='right', fill='y')
    
    def _on_mousewheel(self, event):
        """Manejar scroll con mouse"""
        self.task_canvas.yview_scroll(int(-1*(event.delta/120)), "units")
    
    def add_task_dialog(self):
        """Mostrar diálogo para agregar nueva tarea"""
        dialog = TaskDialog(self.root, subjects=list(self.task_manager.subjects))
        if dialog.result:
            task = self.task_manager.add_task(**dialog.result)
            if task:
                self.refresh_task_list()
                self.update_dashboard()
                self.update_subject_filter()
                messagebox.showinfo("Éxito", "✅ Tarea agregada correctamente")
    
    def edit_task_dialog(self, task):
        """Mostrar diálogo para editar tarea"""
        dialog = TaskDialog(self.root, task=task, subjects=list(self.task_manager.subjects))
        if dialog.result:
            self.task_manager.update_task(task['id'], **dialog.result)
            self.refresh_task_list()
            self.update_dashboard()
            self.update_subject_filter()
            messagebox.showinfo("Éxito", "✅ Tarea actualizada correctamente")
    
    def toggle_task(self, task_id):
        """Alternar estado de tarea"""
        self.task_manager.toggle_task(task_id)
        self.refresh_task_list()
        self.update_dashboard()
    
    def delete_task(self, task_id):
        """Eliminar tarea con confirmación"""
        if messagebox.askyesno("Confirmar Eliminación", 
                              "¿Estás seguro de que quieres eliminar esta tarea?\n\n"
                              "Esta acción no se puede deshacer."):
            self.task_manager.delete_task(task_id)
            self.refresh_task_list()
            self.update_dashboard()
            messagebox.showinfo("Eliminado", "🗑️ Tarea eliminada correctamente")
    
    def apply_filters(self):
        """Aplicar filtros seleccionados"""
        self.current_filters.update({
            'category': None if self.category_filter_var.get() == "TODAS" else self.category_filter_var.get(),
            'priority': None if self.priority_filter_var.get() == "TODAS" else self.priority_filter_var.get(),
            'subject': None if self.subject_filter_var.get() == "TODAS" else self.subject_filter_var.get(),
            'show_completed': self.show_completed_var.get(),
            'sort_by': self.sort_var.get()
        })
        self.refresh_task_list()
    
    def refresh_task_list(self):
        """Actualizar lista de tareas"""
        # Limpiar lista actual
        for widget in self.task_scrollable_frame.winfo_children():
            widget.destroy()
        
        # Obtener tareas filtradas
        search_term = self.search_var.get() if hasattr(self, 'search_var') else ""
        tasks = self.task_manager.get_filtered_tasks(
            search_term=search_term,
            category_filter=self.current_filters['category'],
            priority_filter=self.current_filters['priority'],
            subject_filter=self.current_filters['subject'],
            show_completed=self.current_filters['show_completed'],
            sort_by=self.current_filters['sort_by']
        )
        
        # Actualizar contador
        if hasattr(self, 'task_count_label'):
            total = len(tasks)
            pending = len([t for t in tasks if not t['completed']])
            self.task_count_label.configure(text=f"📊 Mostrando {total} tareas ({pending} pendientes)")
        
        if not tasks:
            # Mensaje cuando no hay tareas
            no_tasks_frame = ttk.Frame(self.task_scrollable_frame)
            no_tasks_frame.pack(fill='both', expand=True, pady=50)
            
            ttk.Label(no_tasks_frame, 
                     text="🎯 No hay tareas para mostrar\n\n"
                          "Usa los filtros o agrega una nueva tarea",
                     font=self.fonts['subtitle'],
                     foreground='gray',
                     justify='center').pack(expand=True)
        else:
            # Mostrar tareas
            for task in tasks:
                if self.view_mode.get() == "detailed":
                    self.create_detailed_task_widget(task)
                else:
                    self.create_compact_task_widget(task)
        
        # Actualizar región de scroll
        self.task_scrollable_frame.update_idletasks()
        self.task_canvas.configure(scrollregion=self.task_canvas.bbox("all"))
    
    def create_detailed_task_widget(self, task):
        """Crear widget detallado para una tarea"""
        # Frame principal
        task_frame = tk.Frame(self.task_scrollable_frame, bg='white', relief='solid', 
                             borderwidth=1, padx=15, pady=12)
        task_frame.pack(fill='x', padx=5, pady=3)
        
        # Frame superior - título y controles
        header_frame = tk.Frame(task_frame, bg='white')
        header_frame.pack(fill='x', pady=(0, 8))
        
        # Checkbox
        var = tk.BooleanVar(value=task['completed'])
        checkbox = tk.Checkbutton(header_frame, variable=var, bg='white',
                                 command=lambda: self.toggle_task(task['id']),
                                 font=self.fonts['body'])
        checkbox.pack(side='left', padx=(0, 10))
        
        # Título de la tarea
        text_color = 'gray' if task['completed'] else 'black'
        task_font = self.fonts['body']
        if task['completed']:
            task_font = font.Font(family="Segoe UI", size=10, overstrike=True)
        
        desc_label = tk.Label(header_frame, text=task['description'],
                             font=task_font, bg='white', fg=text_color,
                             wraplength=500, justify='left')
        desc_label.pack(side='left', fill='x', expand=True, anchor='w')
        
        # Botones de acción
        action_frame = tk.Frame(header_frame, bg='white')
        action_frame.pack(side='right')
        
        edit_btn = tk.Button(action_frame, text="✏️", command=lambda: self.edit_task_dialog(task),
                            bg=self.colors['info'], fg='white', relief='flat', 
                            width=3, font=('Arial', 10), cursor='hand2')
        edit_btn.pack(side='left', padx=2)
        
        delete_btn = tk.Button(action_frame, text="🗑️", command=lambda: self.delete_task(task['id']),
                              bg=self.colors['accent'], fg='white', relief='flat',
                              width=3, font=('Arial', 10), cursor='hand2')
        delete_btn.pack(side='left', padx=2)
        
        # Frame de información
        info_frame = tk.Frame(task_frame, bg='white')
        info_frame.pack(fill='x', pady=5)
        
        # Prioridad
        priority = TaskPriority[task.get('priority', 'MEDIUM')]
        priority_label = tk.Label(info_frame, text=f"{priority.value[0]} {priority.value[1]}",
                                 bg='white', fg=priority.value[2], font=self.fonts['small'])
        priority_label.pack(side='left', padx=(0, 15))
        
        # Categoría
        category = TaskCategory[task.get('category', 'ESTUDIOS')]
        category_label = tk.Label(info_frame, text=f"{category.value[0]} {category.value[1]}",
                                 bg='white', fg=category.value[2], font=self.fonts['small'])
        category_label.pack(side='left', padx=(0, 15))
        
        # Materia
        if task.get('subject'):
            subject_label = tk.Label(info_frame, text=f"📚 {task['subject']}",
                                   bg='white', fg=self.colors['secondary'], font=self.fonts['small'])
            subject_label.pack(side='left', padx=(0, 15))
        
        # Fecha límite
        if task.get('due_date'):
            due_date = datetime.fromisoformat(task['due_date'])
            now = datetime.now()
            
            if due_date < now and not task['completed']:
                date_color = self.colors['accent']
                date_text = f"⚠️ Vencida: {due_date.strftime('%d/%m/%Y %H:%M')}"
            else:
                date_color = self.colors['dark']
                date_text = f"📅 {due_date.strftime('%d/%m/%Y %H:%M')}"
            
            date_label = tk.Label(info_frame, text=date_text,
                                 bg='white', fg=date_color, font=self.fonts['small'])
            date_label.pack(side='left', padx=(0, 15))
        
        # Tiempo estimado
        if task.get('estimated_time', 0) > 0:
            time_text = f"⏱️ {task['estimated_time']}min"
            time_label = tk.Label(info_frame, text=time_text,
                                 bg='white', fg='gray', font=self.fonts['small'])
            time_label.pack(side='left')
        
        # Notas (si existen)
        if task.get('notes'):
            notes_frame = tk.Frame(task_frame, bg='#f8f9fa', relief='solid', borderwidth=1)
            notes_frame.pack(fill='x', pady=(8, 0))
            
            notes_label = tk.Label(notes_frame, text=f"💭 {task['notes']}",
                                  bg='#f8f9fa', fg='gray', font=self.fonts['small'],
                                  wraplength=600, justify='left')
            notes_label.pack(padx=10, pady=5, anchor='w')
    
    def create_compact_task_widget(self, task):
        """Crear widget compacto para una tarea"""
        task_frame = tk.Frame(self.task_scrollable_frame, bg='white', relief='solid',
                             borderwidth=1, padx=10, pady=6)
        task_frame.pack(fill='x', padx=5, pady=1)
        
        # Checkbox
        var = tk.BooleanVar(value=task['completed'])
        checkbox = tk.Checkbutton(task_frame, variable=var, bg='white',
                                 command=lambda: self.toggle_task(task['id']))
        checkbox.pack(side='left', padx=(0, 8))
        
        # Prioridad
        priority = TaskPriority[task.get('priority', 'MEDIUM')]
        priority_label = tk.Label(task_frame, text=priority.value[0], bg='white',
                                 fg=priority.value[2], font=('Arial', 12))
        priority_label.pack(side='left', padx=(0, 8))
        
        # Descripción
        text_color = 'gray' if task['completed'] else 'black'
        task_font = self.fonts['small']
        if task['completed']:
            task_font = font.Font(family="Segoe UI", size=9, overstrike=True)
        
        desc_label = tk.Label(task_frame, text=task['description'],
                             font=task_font, bg='white', fg=text_color,
                             wraplength=400, justify='left')
        desc_label.pack(side='left', fill='x', expand=True, anchor='w')
        
        # Materia (si existe)
        if task.get('subject'):
            subject_label = tk.Label(task_frame, text=f"[{task['subject']}]",
                                   bg='white', fg=self.colors['secondary'], font=self.fonts['small'])
            subject_label.pack(side='right', padx=(0, 8))
        
        # Fecha límite (si existe)
        if task.get('due_date'):
            due_date = datetime.fromisoformat(task['due_date'])
            date_text = due_date.strftime('%d/%m')
            date_color = self.colors['accent'] if due_date < datetime.now() and not task['completed'] else 'gray'
            
            date_label = tk.Label(task_frame, text=date_text,
                                 bg='white', fg=date_color, font=self.fonts['small'])
            date_label.pack(side='right', padx=(0, 8))
        
        # Botones de acción
        delete_btn = tk.Button(task_frame, text="🗑️", command=lambda: self.delete_task(task['id']),
                              bg=self.colors['accent'], fg='white', relief='flat',
                              width=2, font=('Arial', 8), cursor='hand2')
        delete_btn.pack(side='right')
    
    def update_subject_filter(self):
        """Actualizar combo de filtro por materia"""
        subjects = ["TODAS"] + sorted(list(self.task_manager.subjects))
        self.subject_combo.configure(values=subjects)
    
    def update_dashboard(self):
        """Actualizar información del dashboard"""
        # Actualizar métricas
        total_tasks = len(self.task_manager.tasks)
        completed_tasks = len([t for t in self.task_manager.tasks if t['completed']])
        pending_tasks = total_tasks - completed_tasks
        overdue_tasks = len(self.task_manager.get_overdue_tasks())
        
        if hasattr(self, 'total_tasks_card'):
            self.total_tasks_card.value_label.configure(text=str(total_tasks))
            self.pending_tasks_card.value_label.configure(text=str(pending_tasks))
            self.completed_tasks_card.value_label.configure(text=str(completed_tasks))
            self.overdue_tasks_card.value_label.configure(text=str(overdue_tasks))
        
        # Actualizar listas
        self.update_urgent_tasks()
        self.update_upcoming_tasks()
        self.update_calendar_view()
        self.update_statistics()
    
    def update_urgent_tasks(self):
        """Actualizar lista de tareas urgentes"""
        if hasattr(self, 'urgent_listbox'):
            self.urgent_listbox.delete(0, tk.END)
            urgent_tasks = [t for t in self.task_manager.tasks 
                           if not t['completed'] and t.get('priority') in ['HIGH', 'URGENT']]
            
            for task in urgent_tasks[:10]:  # Mostrar solo las primeras 10
                priority_icon = TaskPriority[task['priority']].value[0]
                text = f"{priority_icon} {task['description'][:50]}..."
                self.urgent_listbox.insert(tk.END, text)
    
    def update_upcoming_tasks(self):
        """Actualizar lista de próximas tareas"""
        if hasattr(self, 'upcoming_listbox'):
            self.upcoming_listbox.delete(0, tk.END)
            upcoming = self.task_manager.get_upcoming_tasks(7)
            
            for task in upcoming[:10]:  # Mostrar solo las primeras 10
                due_date = datetime.fromisoformat(task['due_date'])
                days_left = (due_date - datetime.now()).days
                
                if days_left == 0:
                    date_text = "Hoy"
                elif days_left == 1:
                    date_text = "Mañana"
                else:
                    date_text = f"{days_left} días"
                
                text = f"📅 {date_text}: {task['description'][:40]}..."
                self.upcoming_listbox.insert(tk.END, text)
    
    def update_calendar_view(self):
        """Actualizar vista de calendario"""
        if hasattr(self, 'calendar_text'):
            self.calendar_text.delete('1.0', tk.END)
            
            # Agrupar tareas por fecha
            tasks_by_date = {}
            for task in self.task_manager.tasks:
                if task.get('due_date') and not task['completed']:
                    due_date = datetime.fromisoformat(task['due_date']).date()
                    if due_date not in tasks_by_date:
                        tasks_by_date[due_date] = []
                    tasks_by_date[due_date].append(task)
            
            # Mostrar calendario
            self.calendar_text.insert(tk.END, "📅 CALENDARIO DE TAREAS\n")
            self.calendar_text.insert(tk.END, "=" * 50 + "\n\n")
            
            # Ordenar fechas
            sorted_dates = sorted(tasks_by_date.keys())
            
            for date in sorted_dates:
                # Encabezado de fecha
                date_str = date.strftime("%A, %d de %B %Y")
                self.calendar_text.insert(tk.END, f"📆 {date_str.upper()}\n")
                self.calendar_text.insert(tk.END, "-" * 40 + "\n")
                
                # Tareas del día
                for task in tasks_by_date[date]:
                    priority_icon = TaskPriority[task.get('priority', 'MEDIUM')].value[0]
                    category_icon = TaskCategory[task.get('category', 'ESTUDIOS')].value[0]
                    due_time = datetime.fromisoformat(task['due_date']).strftime("%H:%M")
                    
                    line = f"{priority_icon} {category_icon} {due_time} - {task['description']}\n"
                    
                    if task.get('subject'):
                        line += f"    📚 {task['subject']}\n"
                    
                    if task.get('estimated_time', 0) > 0:
                        line += f"    ⏱️ {task['estimated_time']} minutos\n"
                    
                    self.calendar_text.insert(tk.END, line + "\n")
                
                self.calendar_text.insert(tk.END, "\n")
    

    def show_statistics(self):
        """Cambiar a la pestaña de estadísticas"""
        self.notebook.select(3)  # Seleccionar la pestaña de estadísticas (índice 3)
        self.update_statistics()  # Actualizar las estadísticas

    def update_statistics(self):
        """Actualizar estadísticas detalladas"""
        if hasattr(self, 'stats_text'):
            self.stats_text.delete('1.0', tk.END)
            
            tasks = self.task_manager.tasks
            total = len(tasks)
            completed = len([t for t in tasks if t['completed']])
            pending = total - completed
            
            self.stats_text.insert(tk.END, "📈 ESTADÍSTICAS DETALLADAS\n")
            self.stats_text.insert(tk.END, "=" * 60 + "\n\n")
            
            # Estadísticas generales
            self.stats_text.insert(tk.END, "📊 RESUMEN GENERAL\n")
            self.stats_text.insert(tk.END, f"   • Total de tareas: {total}\n")
            self.stats_text.insert(tk.END, f"   • Completadas: {completed} ({completed/total*100:.1f}%)\n" if total > 0 else "   • Completadas: 0 (0.0%)\n")
            self.stats_text.insert(tk.END, f"   • Pendientes: {pending}\n")
            self.stats_text.insert(tk.END, f"   • Vencidas: {len(self.task_manager.get_overdue_tasks())}\n")
            self.stats_text.insert(tk.END, f"   • Próximas (7 días): {len(self.task_manager.get_upcoming_tasks())}\n\n")
            
            # Estadísticas por prioridad
            self.stats_text.insert(tk.END, "🔥 POR PRIORIDAD\n")
            for priority in TaskPriority:
                count = len([t for t in tasks if t.get('priority') == priority.name])
                pending_count = len([t for t in tasks if t.get('priority') == priority.name and not t['completed']])
                self.stats_text.insert(tk.END, f"   {priority.value[0]} {priority.value[1]}: {count} total, {pending_count} pendientes\n")
            
            self.stats_text.insert(tk.END, "\n")
            
            # Estadísticas por categoría
            self.stats_text.insert(tk.END, "📚 POR CATEGORÍA\n")
            for category in TaskCategory:
                count = len([t for t in tasks if t.get('category') == category.name])
                pending_count = len([t for t in tasks if t.get('category') == category.name and not t['completed']])
                if count > 0:
                    self.stats_text.insert(tk.END, f"   {category.value[0]} {category.value[1]}: {count} total, {pending_count} pendientes\n")
            
            self.stats_text.insert(tk.END, "\n")
            
            # Estadísticas por materia
            if self.task_manager.subjects:
                self.stats_text.insert(tk.END, "🎓 POR MATERIA\n")
                for subject in sorted(self.task_manager.subjects):
                    count = len([t for t in tasks if t.get('subject') == subject])
                    pending_count = len([t for t in tasks if t.get('subject') == subject and not t['completed']])
                    self.stats_text.insert(tk.END, f"   📖 {subject}: {count} total, {pending_count} pendientes\n")
                
                self.stats_text.insert(tk.END, "\n")
            
            # Productividad
            if completed > 0:
                self.stats_text.insert(tk.END, "⚡ PRODUCTIVIDAD\n")
                
                # Tareas completadas por día (últimos 7 días)
                today = datetime.now().date()
                completed_this_week = 0
                for i in range(7):
                    date = today - timedelta(days=i)
                    daily_completed = len([t for t in tasks if t.get('completed_at') and 
                                         datetime.fromisoformat(t['completed_at']).date() == date])
                    completed_this_week += daily_completed
                
                avg_daily = completed_this_week / 7
                self.stats_text.insert(tk.END, f"   • Promedio diario (7 días): {avg_daily:.1f} tareas\n")
                self.stats_text.insert(tk.END, f"   • Completadas esta semana: {completed_this_week}\n")
                
                # Tiempo estimado total
                total_estimated_time = sum(t.get('estimated_time', 0) for t in tasks if t['completed'])
                if total_estimated_time > 0:
                    hours = total_estimated_time // 60
                    minutes = total_estimated_time % 60
                    self.stats_text.insert(tk.END, f"   • Tiempo total invertido: {hours}h {minutes}m\n")
    
    def show_dashboard(self):
        """Cambiar a la pestaña dashboard"""
        self.notebook.select(1)
        self.update_dashboard()
    
    def show_overdue_tasks(self):
        """Mostrar tareas vencidas"""
        overdue = self.task_manager.get_overdue_tasks()
        if not overdue:
            messagebox.showinfo("Sin tareas vencidas", "🎉 ¡Excelente! No tienes tareas vencidas.")
            return
        
        # Crear ventana de tareas vencidas
        overdue_window = tk.Toplevel(self.root)
        overdue_window.title("⚠️ Tareas Vencidas")
        overdue_window.geometry("800x600")
        overdue_window.grab_set()
        
        ttk.Label(overdue_window, text="⚠️ Tareas Vencidas", style='Title.TLabel').pack(pady=20)
        
        # Lista de tareas vencidas
        frame = ttk.Frame(overdue_window)
        frame.pack(fill='both', expand=True, padx=20, pady=10)
        
        listbox = tk.Listbox(frame, font=self.fonts['body'])
        scrollbar = ttk.Scrollbar(frame, orient='vertical', command=listbox.yview)
        listbox.configure(yscrollcommand=scrollbar.set)
        
        for task in overdue:
            due_date = datetime.fromisoformat(task['due_date'])
            days_overdue = (datetime.now() - due_date).days
            priority_icon = TaskPriority[task.get('priority', 'MEDIUM')].value[0]
            
            text = f"{priority_icon} {task['description']} (Vencida hace {days_overdue} días)"
            listbox.insert(tk.END, text)
        
        listbox.pack(side='left', fill='both', expand=True)
        scrollbar.pack(side='right', fill='y')
        
        ttk.Button(overdue_window, text="Cerrar", command=overdue_window.destroy).pack(pady=20)
    
    def show_upcoming_tasks(self):
        """Mostrar próximas tareas"""
        upcoming = self.task_manager.get_upcoming_tasks(7)
        if not upcoming:
            messagebox.showinfo("Sin próximas tareas", "📅 No tienes tareas próximas a vencer en los próximos 7 días.")
            return
        
        # Cambiar a vista de calendario
        self.notebook.select(2)
    
    def clean_completed_tasks(self):
        """Limpiar tareas completadas"""
        completed_count = len([t for t in self.task_manager.tasks if t['completed']])
        
        if completed_count == 0:
            messagebox.showinfo("Sin tareas completadas", "No hay tareas completadas para eliminar.")
            return
        
        if messagebox.askyesno("Confirmar limpieza", 
                              f"¿Estás seguro de que quieres eliminar {completed_count} tareas completadas?\n\n"
                              "Esta acción no se puede deshacer."):
            self.task_manager.tasks = [t for t in self.task_manager.tasks if not t['completed']]
            self.task_manager.save_tasks()
            self.refresh_task_list()
            self.update_dashboard()
            messagebox.showinfo("Limpieza completada", f"🧹 Se eliminaron {completed_count} tareas completadas.")
    
    def manage_subjects(self):
        """Gestionar materias/asignaturas"""
        subjects_window = tk.Toplevel(self.root)
        subjects_window.title("📚 Gestionar Materias")
        subjects_window.geometry("500x400")
        subjects_window.grab_set()
        
        ttk.Label(subjects_window, text="📚 Gestionar Materias", style='Title.TLabel').pack(pady=20)
        
        # Lista de materias
        frame = ttk.Frame(subjects_window)
        frame.pack(fill='both', expand=True, padx=20, pady=10)
        
        subjects_listbox = tk.Listbox(frame, font=self.fonts['body'])
        subjects_scroll = ttk.Scrollbar(frame, orient='vertical', command=subjects_listbox.yview)
        subjects_listbox.configure(yscrollcommand=subjects_scroll.set)
        
        # Llenar lista
        for subject in sorted(self.task_manager.subjects):
            subjects_listbox.insert(tk.END, subject)
        
        subjects_listbox.pack(side='left', fill='both', expand=True)
        subjects_scroll.pack(side='right', fill='y')
        
        # Controles
        controls_frame = ttk.Frame(subjects_window)
        controls_frame.pack(fill='x', padx=20, pady=10)
        
        new_subject_var = tk.StringVar()
        ttk.Entry(controls_frame, textvariable=new_subject_var, font=self.fonts['body']).pack(side='left', fill='x', expand=True, padx=(0, 10))
        
        def add_subject():
            subject = new_subject_var.get().strip()
            if subject and subject not in self.task_manager.subjects:
                self.task_manager.subjects.add(subject)
                self.task_manager.save_tasks()
                subjects_listbox.insert(tk.END, subject)
                new_subject_var.set("")
                self.update_subject_filter()
        
        def delete_subject():
            selection = subjects_listbox.curselection()
            if selection:
                subject = subjects_listbox.get(selection[0])
                if messagebox.askyesno("Confirmar", f"¿Eliminar la materia '{subject}'?"):
                    self.task_manager.subjects.discard(subject)
                    self.task_manager.save_tasks()
                    subjects_listbox.delete(selection[0])
                    self.update_subject_filter()
        
        ttk.Button(controls_frame, text="Agregar", command=add_subject).pack(side='left', padx=(0, 5))
        ttk.Button(controls_frame, text="Eliminar", command=delete_subject).pack(side='left')
        
        ttk.Button(subjects_window, text="Cerrar", command=subjects_window.destroy).pack(pady=20)
    
    def export_tasks(self):
        """Exportar tareas a archivo"""
        filename = filedialog.asksaveasfilename(
            title="Exportar Tareas",
            defaultextension=".json",
            filetypes=[("Archivo JSON", "*.json"), ("Todos los archivos", "*.*")]
        )
        
        if filename:
            if self.task_manager.export_to_json(filename):
                messagebox.showinfo("Éxito", f"📤 Tareas exportadas correctamente a:\n{filename}")
            else:
                messagebox.showerror("Error", "❌ Error al exportar las tareas.")
    
    def import_tasks(self):
        """Importar tareas desde archivo"""
        filename = filedialog.askopenfilename(
            title="Importar Tareas",
            filetypes=[("Archivo JSON", "*.json"), ("Todos los archivos", "*.*")]
        )
        
        if filename:
            count = self.task_manager.import_from_json(filename)
            if count > 0:
                self.refresh_task_list()
                self.update_dashboard()
                self.update_subject_filter()
                messagebox.showinfo("Éxito", f"📥 Se importaron {count} tareas correctamente.")
            else:
                messagebox.showerror("Error", "❌ Error al importar las tareas o el archivo está vacío.")
    
    def backup_tasks(self):
        """Crear copia de seguridad automática"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        backup_filename = f"backup_tasks_{timestamp}.json"
        
        if self.task_manager.export_to_json(backup_filename):
            messagebox.showinfo("Copia de Seguridad", f"🔄 Copia de seguridad creada:\n{backup_filename}")
        else:
            messagebox.showerror("Error", "❌ Error al crear la copia de seguridad.")
    
    def show_settings(self):
        """Mostrar configuraciones"""
        settings_window = tk.Toplevel(self.root)
        settings_window.title("⚙️ Configuración")
        settings_window.geometry("400x300")
        settings_window.grab_set()
        
        ttk.Label(settings_window, text="⚙️ Configuración", style='Title.TLabel').pack(pady=20)
        
        # Configuraciones futuras
        info_frame = ttk.Frame(settings_window)
        info_frame.pack(expand=True, fill='both', padx=20, pady=20)
        
        ttk.Label(info_frame, text="🚧 Panel de configuración\nen desarrollo", 
                 style='Subtitle.TLabel', justify='center').pack(expand=True)
        
        ttk.Button(settings_window, text="Cerrar", command=settings_window.destroy).pack(pady=20)
    
    def show_help(self):
        """Mostrar guía de uso"""
        help_window = tk.Toplevel(self.root)
        help_window.title("📖 Guía de Uso")
        help_window.geometry("700x500")
        help_window.grab_set()
        
        ttk.Label(help_window, text="📖 Guía de Uso", style='Title.TLabel').pack(pady=20)
        
        # Texto de ayuda
        help_frame = ttk.Frame(help_window)
        help_frame.pack(fill='both', expand=True, padx=20, pady=10)
        
        help_text = tk.Text(help_frame, wrap='word', font=self.fonts['body'])
        help_scroll = ttk.Scrollbar(help_frame, orient='vertical', command=help_text.yview)
        help_text.configure(yscrollcommand=help_scroll.set)
        
        help_content = """
🎓 SISTEMA DE GESTIÓN DE TAREAS UNIVERSITARIO

🚀 CARACTERÍSTICAS PRINCIPALES:
• Gestión completa de tareas académicas
• Prioridades y categorías personalizables
• Recordatorios automáticos
• Dashboard con métricas
• Vista de calendario
• Estadísticas detalladas

📝 CÓMO USAR:
1. Hacer clic en "➕ Nueva Tarea" para agregar tareas
2. Completar los campos: descripción, prioridad, categoría, materia, fecha límite
3. Usar filtros para organizar la vista
4. Marcar tareas como completadas con el checkbox
5. Editar tareas haciendo clic en el botón ✏️
6. Eliminar tareas con el botón 🗑️

🔍 FILTROS:
• Buscar por texto en descripción, materia o notas
• Filtrar por categoría (Estudios, Exámenes, Proyectos, etc.)
• Filtrar por prioridad (Baja, Media, Alta, Urgente)
• Filtrar por materia específica
• Mostrar/ocultar tareas completadas

📊 DASHBOARD:
• Métricas generales de productividad
• Lista de tareas urgentes
• Próximas fechas límite
• Progreso visual

📅 CALENDARIO:
• Vista cronológica de todas las tareas con fecha límite
• Organizado por días
• Información completa de cada tarea

📈 ESTADÍSTICAS:
• Análisis detallado por prioridad, categoría y materia
• Métricas de productividad
• Tiempo estimado invertido

🔄 COPIA DE SEGURIDAD:
• Exportar tareas a archivo JSON
• Importar tareas desde archivo
• Crear copias de seguridad automáticas

⏰ NOTIFICACIONES:
• Recordatorios automáticos cuando una tarea está próxima a vencer
• Alertas para tareas vencidas

💡 CONSEJOS:
• Usa prioridades para organizar tu trabajo
• Asigna tiempo estimado para planificar mejor
• Revisa regularmente el dashboard
• Mantén las materias organizadas
• Haz copias de seguridad periódicas
"""
        
        help_text.insert('1.0', help_content)
        help_text.configure(state='disabled')
        
        help_text.pack(side='left', fill='both', expand=True)
        help_scroll.pack(side='right', fill='y')
        
        ttk.Button(help_window, text="Cerrar", command=help_window.destroy).pack(pady=20)
    
    def show_about(self):
        """Mostrar información de la aplicación"""
        messagebox.showinfo("Acerca de", 
                           "🎓 Sistema de Gestión de Tareas Universitario v2.0\n\n"
                           "Una aplicación completa para la gestión de tareas académicas\n"
                           "diseñada especialmente para estudiantes universitarios.\n\n"
                           "Características:\n"
                           "✅ Gestión avanzada de tareas\n"
                           "✅ Dashboard interactivo\n"
                           "✅ Vista de calendario\n"
                           "✅ Estadísticas detalladas\n"
                           "✅ Notificaciones automáticas\n"
                           "✅ Importar/Exportar datos\n\n"
                           "Desarrollado con Python y Tkinter\n"
                           "© 2024 - Versión Universitaria Avanzada")
    
    def auto_save(self):
        """Guardar automáticamente cada 5 minutos"""
        self.task_manager.save_tasks()
        # Programar próximo auto-guardado
        self.root.after(300000, self.auto_save)  # 5 minutos = 300000 ms
    
    def quit_app(self):
        """Cerrar aplicación"""
        if messagebox.askyesno("Confirmar salida", "¿Estás seguro de que quieres salir?"):
            self.notification_manager.stop()
            self.task_manager.save_tasks()
            self.root.destroy()

def main():
    """Función principal"""
    # Crear ventana principal
    root = tk.Tk()
    
    # Crear aplicación
    app = UniversityTodoApp(root)
    
    # Configurar cierre de aplicación
    root.protocol("WM_DELETE_WINDOW", app.quit_app)
    
    # Centrar ventana
    root.update_idletasks()
    x = (root.winfo_screenwidth() // 2) - (root.winfo_width() // 2)
    y = (root.winfo_screenheight() // 2) - (root.winfo_height() // 2)
    root.geometry(f"+{x}+{y}")
    
    # Ejecutar aplicación
    try:
        root.mainloop()
    except KeyboardInterrupt:
        app.notification_manager.stop()
        root.destroy()

if __name__ == "__main__":
    main()