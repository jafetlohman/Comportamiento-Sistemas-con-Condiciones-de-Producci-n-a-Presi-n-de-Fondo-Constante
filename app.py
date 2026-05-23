#=====================================================================================================
#Librerías
import tkinter as tk
from tkinter import ttk
import customtkinter as ctk
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg, NavigationToolbar2Tk
from matplotlib.figure import Figure
import numpy as np
from mpl_toolkits.mplot3d import Axes3D
#=====================================================================================================

# Importaciones de tu lógica existente
try:
    from core import Parametros as prm
    from core.Modelos import p_mantenimiento, q_mantenimiento, p_impermeable, q_impermeable
except ImportError:
    # Simulación para que el código corra si no están los archivos core (para pruebas)
    print("Aviso: Usando módulos dummy. Asegúrate de tener la carpeta 'core'.")
    class DummyPrm:
        phi=0.2; mu=2; ct=1e-5; k=50; L=1000; b=100; h=20; B=1.1; pi=3000; pwf=1000; eta=1; delta_p=2000; A=2000; conversion_factor=1
    prm = DummyPrm()
    def p_mantenimiento(x, t): return prm.pi - (prm.delta_p * (1 - x/prm.L) * np.exp(-t/100))
    def q_mantenimiento(t): return 500 * np.exp(-t/50)
    p_impermeable = p_mantenimiento
    q_impermeable = q_mantenimiento

# Configuración de apariencia global de CustomTkinter
ctk.set_appearance_mode("System")  # Modos: "System" (standard), "Dark", "Light"
ctk.set_default_color_theme("blue")  # Temas: "blue" (standard), "green", "dark-blue"

class App(ctk.CTk):
    def __init__(self):
        super().__init__()

        # --- Configuración de la Ventana ---
        self.title("Simulador de Yacimiento de Flujo Lineal | Proyecto APP_1")
        self.geometry("1200x800")
        
        # Configurar grid layout (1 fila, 2 columnas)
        self.grid_columnconfigure(1, weight=1) # Columna de gráficas expandible
        self.grid_rowconfigure(0, weight=1)

        self.create_sidebar()
        self.create_main_content()

    def create_sidebar(self):
        # Panel Lateral (Controles)
        self.sidebar_frame = ctk.CTkFrame(self, width=320, corner_radius=0)
        self.sidebar_frame.grid(row=0, column=0, sticky="nsew", padx=0, pady=0)
        
        # Título del Software
        self.logo_label = ctk.CTkLabel(self.sidebar_frame, text="Simulador APP", font=ctk.CTkFont(size=24, weight="bold"))
        self.logo_label.pack(pady=(15, 5))
        
        self.sub_label = ctk.CTkLabel(self.sidebar_frame, text="Análisis de Presión Lineal", font=ctk.CTkFont(size=13, slant="italic"))
        self.sub_label.pack(pady=(0, 10))

        # Tabview para organizar Inputs
        self.tabview = ctk.CTkTabview(self.sidebar_frame, width=300, height=260)
        self.tabview.pack(padx=10, pady=5)
        self.tabview.add("Yacimiento")
        self.tabview.add("Fluidos/Roca")
        self.tabview.add("Presiones")

        self.param_entries = {}
        self.build_param_inputs()

        # Sección de Modelo (RadioButtons modernos)
        self.model_frame = ctk.CTkFrame(self.sidebar_frame, fg_color="transparent")
        self.model_frame.pack(pady=5, padx=15, fill="x")
        
        self.model_label = ctk.CTkLabel(self.model_frame, text="Modelo de Frontera Externa:", font=ctk.CTkFont(weight="bold"))
        self.model_label.pack(anchor="w")

        self.caso_var = tk.StringVar(value="1")
        self.rb1 = ctk.CTkRadioButton(self.model_frame, text="Mantenimiento de Presión", variable=self.caso_var, value="1")
        self.rb1.pack(anchor="w", pady=(5, 5))
        self.rb2 = ctk.CTkRadioButton(self.model_frame, text="Frontera Impermeable", variable=self.caso_var, value="2")
        self.rb2.pack(anchor="w", pady=5)
        
        # BOTONES

        # Botón de Acción Principal 
        self.main_button = ctk.CTkButton(self.sidebar_frame, text="Calcular y Graficar", 
                                         font=ctk.CTkFont(size=15, weight="bold"),
                                         height=35,
                                         command=self.run_simulation)
        self.main_button.pack(pady=(10, 5), padx=20, fill="x")

        # Botón de Acción 3D
        self.btn_3d = ctk.CTkButton(self.sidebar_frame, text="Superficie 3D", 
                                    font=ctk.CTkFont(size=14, weight="bold"),
                                    height=35,
                                    fg_color="#8e44ad", hover_color="#9b59b6",
                                    command=self.show_3d_surface)
        self.btn_3d.pack(pady=(0, 10), padx=20, fill="x")

        # Botón de Acción Tabla 
        self.btn_table = ctk.CTkButton(self.sidebar_frame, text="Ver Tabla de Resultados", 
                                       font=ctk.CTkFont(size=14, weight="bold"),
                                       height=35,
                                       fg_color="#27ae60", hover_color="#2ecc71",
                                       command=self.show_summary_table)
        self.btn_table.pack(pady=(0, 10), padx=20, fill="x")

        # Control de Tema (Oscuro/Claro) 
        self.appearance_mode_label = ctk.CTkLabel(self.sidebar_frame, text="Visualización:", anchor="w")
        self.appearance_mode_label.pack(side="bottom", padx=20, pady=(5, 0))
        self.appearance_mode_optionemenu = ctk.CTkOptionMenu(self.sidebar_frame, values=["System", "Light", "Dark"],
                                                                       command=self.change_appearance_mode_event)
        self.appearance_mode_optionemenu.pack(side="bottom", padx=20, pady=(0, 15))

    def build_param_inputs(self):
        # Definición estructurada de parámetros
        structure = {
            "Yacimiento": [
                ("Longitud (L)", "L", prm.L, "ft"),
                ("Ancho (b)", "b", prm.b, "ft"),
                ("Altura (h)", "h", prm.h, "ft")
            ],
            "Fluidos/Roca": [
                ("Permeabilidad (k)", "k", prm.k, "md"),
                ("Porosidad (φ)", "phi", prm.phi, "frac"),
                ("Viscosidad (μ)", "mu", prm.mu, "cp"),
                ("Compresibilidad (ct)", "ct", prm.ct, "psi⁻¹"),
                ("Factor Vol. (B)", "B", prm.B, "rb/stb")
            ],
            "Presiones": [
                ("Presión Inicial (pi)", "pi", prm.pi, "psia"),
                ("Presión Fondo (pwf)", "pwf", prm.pwf, "psia")
            ]
        }

        for tab_name, params in structure.items():
            tab = self.tabview.tab(tab_name)
            tab.grid_columnconfigure(1, weight=1) # Alinear entries

            for i, (label_text, key, default_val, unit) in enumerate(params):
                # Label
                lbl = ctk.CTkLabel(tab, text=f"{label_text}:", anchor="w")
                lbl.grid(row=i, column=0, padx=(5, 10), pady=8, sticky="w")
                
                # Entry y Unidad en un frame contenedor
                entry_frame = ctk.CTkFrame(tab, fg_color="transparent")
                entry_frame.grid(row=i, column=1, pady=8, sticky="ew")
                
                entry = ctk.CTkEntry(entry_frame, width=80, justify="right")
                entry.insert(0, str(default_val))
                entry.pack(side="left", expand=True, fill="x")
                self.param_entries[key] = entry
                
                unit_lbl = ctk.CTkLabel(entry_frame, text=unit, width=40, text_color="gray")
                unit_lbl.pack(side="left", padx=(5, 0))


    def create_main_content(self):
        # Area Principal (Gráficas)
        self.results_frame = ctk.CTkFrame(self, corner_radius=10)
        self.results_frame.grid(row=0, column=1, sticky="nsew", padx=15, pady=15)
        
        # Grid para las dos gráficas
        self.results_frame.grid_rowconfigure(0, weight=1)
        self.results_frame.grid_rowconfigure(1, weight=1)
        self.results_frame.grid_columnconfigure(0, weight=1)

        # Estado inicial (Mensaje de bienvenida)
        self.welcome_label = ctk.CTkLabel(self.results_frame, 
                                          text=" Configurado...\nPresione 'Calcular y Graficar' para visualizar.",
                                          font=ctk.CTkFont(size=16, slant="italic"),
                                          text_color="gray")
        self.welcome_label.grid(row=0, column=0, rowspan=2, sticky="nsew")

    # Funciones de Lógica de Interfaz

    def change_appearance_mode_event(self, new_appearance_mode: str):
        ctk.set_appearance_mode(new_appearance_mode)
        # Forzar redibujado de gráficas para adaptar colores si es necesario
        if hasattr(self, 'fig_p'): self.update_plots_theme()

    def update_plots_theme(self):
        # Ajusta colores de fondo de Matplotlib según el tema de CustomTkinter
        is_dark = ctk.get_appearance_mode() == "Dark"
        bg_color = "#2b2b2b" if is_dark else "#dbdbdb" # Colores por defecto de CTkFrame
        text_color = "white" if is_dark else "black"

        for fig in [self.fig_p, self.fig_q]:
            fig.set_facecolor(bg_color)
            for ax in fig.get_axes():
                ax.set_facecolor(bg_color)
                ax.tick_params(axis='x', colors=text_color)
                ax.tick_params(axis='y', colors=text_color)
                ax.xaxis.label.set_color(text_color)
                ax.yaxis.label.set_color(text_color)
                ax.title.set_color(text_color)
                if ax.get_legend():
                    l = ax.get_legend()
                    l.get_frame().set_facecolor(bg_color)
                    for text in l.get_texts(): text.set_color(text_color)
        
        if hasattr(self, 'canvas_p'): self.canvas_p.draw()
        if hasattr(self, 'canvas_q'): self.canvas_q.draw()


    def validate_and_update_params(self):
        for key, entry in self.param_entries.items():
            try:
                val = float(entry.get())
                setattr(prm, key, val)
            except ValueError:
                tk.messagebox.showerror("Error de Entrada", f"Valor no válido para '{key}'. Ingrese un número.")
                return False
        
        # Recalcular parámetros derivados
        prm.eta = 0.00633 * prm.k / (prm.phi * prm.mu * prm.ct)
        prm.delta_p = prm.pi - prm.pwf
        prm.A = prm.b * prm.h
        prm.conversion_factor = 0.001127 * prm.k * prm.A / (prm.mu * prm.B * prm.L)

        # Forzar la actualización en el namespace de Modelos.py
        try:
            from core import Modelos as mod
            mod.L = prm.L
            mod.pi = prm.pi
            mod.pwf = prm.pwf
            mod.eta = prm.eta
            mod.delta_p = prm.delta_p
            mod.conversion_factor = prm.conversion_factor
        except ImportError:
            pass

        return True

    def run_simulation(self):
        try:
            if not self.validate_and_update_params(): return

            # Eliminar mensaje de bienvenida de forma segura
            if hasattr(self, 'welcome_label') and self.welcome_label is not None:
                try:
                    self.welcome_label.destroy()
                except Exception:
                    pass
                self.welcome_label = None

            # Limpiar widgets previos de gráficas
            for child in self.results_frame.winfo_children():
                child.destroy()

            caso = int(self.caso_var.get())
            
            # Datos de simulación
            tiempos = [0.01, 0.1, 1, 10, 100, 1000]
            x_vals = np.linspace(0, prm.L, 300)
            t_vals = np.logspace(-2, 3, 200)

            # Gráfica 1: Perfiles de Presión
            self.fig_p = Figure(figsize=(5, 4), dpi=100)
            ax_p = self.fig_p.add_subplot(111)
            
            import matplotlib.pyplot as plt
            colors = plt.cm.viridis(np.linspace(0, 0.9, len(tiempos)))

            for i, t in enumerate(tiempos):
                p_vals = [p_mantenimiento(x, t) if caso == 1 else p_impermeable(x, t) for x in x_vals]
                ax_p.plot(x_vals, p_vals, color=colors[i], label=f"t={t} d", linewidth=2)

            ax_p.set_xlabel("Distancia x [ft]", fontweight='bold')
            ax_p.set_ylabel("Presión [psia]", fontweight='bold')
            ax_p.set_title("Comportamiento del Perfil de Presión (Presión Constante)", pad=15, fontweight='bold')
            ax_p.legend(loc='best', fontsize=9)

            # Gráfica 2: Declinación de Gasto 
            self.fig_q = Figure(figsize=(5, 4), dpi=100)
            ax_q = self.fig_q.add_subplot(111)

            if caso == 1:
                q_vals = [q_mantenimiento(t) for t in t_vals]
                ax_q.semilogx(t_vals, q_vals, color='#3498db', linewidth=2.5)
                tit_q = "Declinación (Mantenimiento de Presión)"
            else:
                q_vals = [q_impermeable(t) for t in t_vals]
                ax_q.semilogx(t_vals, q_vals, color='#e74c3c', linewidth=2.5)
                tit_q = "Declinación (Sistema Volumétrico)"

            ax_q.set_xlabel("Tiempo [días]", fontweight='bold')
            ax_q.set_ylabel("Gasto $q_w$ [STB/D]", fontweight='bold')
            ax_q.set_title(tit_q, pad=15, fontweight='bold')
            ax_q.grid(True, which="both", ls="-", alpha=0.5)

            # Aplicar colores de tema antes de dibujar
            self.update_plots_theme()

            # Incrustar en Tkinter
            frame_plot_p = ctk.CTkFrame(self.results_frame, fg_color="transparent")
            frame_plot_p.grid(row=0, column=0, sticky="nsew", padx=5, pady=5)
            
            self.canvas_p = FigureCanvasTkAgg(self.fig_p, master=frame_plot_p)
            self.canvas_p.draw()
            
            # Compatibilidad con cualquier versión de Matplotlib
            try:
                toolbar_p = NavigationToolbar2Tk(self.canvas_p, frame_plot_p, pack_toolbar=False)
                toolbar_p.update()
                toolbar_p.pack(side="bottom", fill="x")
            except TypeError:
                toolbar_p = NavigationToolbar2Tk(self.canvas_p, frame_plot_p)
                toolbar_p.update()
            self.canvas_p.get_tk_widget().pack(side="top", fill="both", expand=True)

            # Contenedor Q
            frame_plot_q = ctk.CTkFrame(self.results_frame, fg_color="transparent")
            frame_plot_q.grid(row=1, column=0, sticky="nsew", padx=5, pady=5)

            self.canvas_q = FigureCanvasTkAgg(self.fig_q, master=frame_plot_q)
            self.canvas_q.draw()
            
            try:
                toolbar_q = NavigationToolbar2Tk(self.canvas_q, frame_plot_q, pack_toolbar=False)
                toolbar_q.update()
                toolbar_q.pack(side="bottom", fill="x")
            except TypeError:
                toolbar_q = NavigationToolbar2Tk(self.canvas_q, frame_plot_q)
                toolbar_q.update()
            self.canvas_q.get_tk_widget().pack(side="top", fill="both", expand=True)

        except Exception as e:
            # Captura de seguridad por si ocurre algún otro fallo
            import traceback
            error_msg = traceback.format_exc()
            tk.messagebox.showerror("Error de Ejecución", f"Ocurrió un error matemático o de sistema:\n{str(e)}")
            print(error_msg)
            
    def show_3d_surface(self):
        try:
            if not self.validate_and_update_params(): 
                return

            # Crear ventana emergente
            top = ctk.CTkToplevel(self)
            top.title("Visualización 3D del Yacimiento")
            top.geometry("900x700") 
            top.lift() 
            
            # Malla de datos
            x_vals = np.linspace(0, prm.L, 50)
            t_vals = np.linspace(1, 1000, 50) 
            
            X, T = np.meshgrid(x_vals, t_vals)
            P = np.zeros_like(X)
            
            caso = int(self.caso_var.get())
            
            # Llenar la matriz de presiones
            for i in range(X.shape[0]):
                for j in range(X.shape[1]):
                    if caso == 1:
                        P[i, j] = p_mantenimiento(X[i, j], T[i, j])
                    else:
                        P[i, j] = p_impermeable(X[i, j], T[i, j])
                        
            # Crear la figura 3D
            fig_3d = Figure(figsize=(8, 6), dpi=100)
            ax_3d = fig_3d.add_subplot(111, projection='3d')
            
            # Graficar la superficie
            surf = ax_3d.plot_surface(X, T, P, cmap='plasma', edgecolor='none', alpha=0.9)
            
            ax_3d.set_xlabel('Distancia x [ft]', fontweight='bold')
            ax_3d.set_ylabel('Tiempo t [días]', fontweight='bold')
            ax_3d.set_zlabel('Presión p [psia]', fontweight='bold')
            
            titulo = "Mantenimiento de Presión" if caso == 1 else "Frontera Impermeable"
            ax_3d.set_title(f"Superficie de Presión p(x,t)\n{titulo}", fontweight='bold')
            
            fig_3d.colorbar(surf, ax=ax_3d, shrink=0.5, aspect=10, pad=0.1, label="Presión [psia]")

            # Adaptar colores al tema actual
            is_dark = ctk.get_appearance_mode() == "Dark"
            bg_color = "#2b2b2b" if is_dark else "#dbdbdb"
            text_color = "white" if is_dark else "black"
            
            fig_3d.set_facecolor(bg_color)
            ax_3d.set_facecolor(bg_color)
            ax_3d.tick_params(colors=text_color)
            ax_3d.xaxis.label.set_color(text_color)
            ax_3d.yaxis.label.set_color(text_color)
            ax_3d.zaxis.label.set_color(text_color)
            ax_3d.title.set_color(text_color)
            
            # Quitar el fondo blanco de los paneles 3D
            ax_3d.xaxis.set_pane_color((1.0, 1.0, 1.0, 0.0))
            ax_3d.yaxis.set_pane_color((1.0, 1.0, 1.0, 0.0))
            ax_3d.zaxis.set_pane_color((1.0, 1.0, 1.0, 0.0))

            # Incrustar en la ventana emergente
            canvas_3d = FigureCanvasTkAgg(fig_3d, master=top)
            canvas_3d.draw()
            
            try:
                toolbar_3d = NavigationToolbar2Tk(canvas_3d, top, pack_toolbar=False)
                toolbar_3d.update()
                toolbar_3d.pack(side="bottom", fill="x")
            except TypeError:
                toolbar_3d = NavigationToolbar2Tk(canvas_3d, top)
                toolbar_3d.update()
                
            canvas_3d.get_tk_widget().pack(side="top", fill="both", expand=True)

        except Exception as e:
            import traceback
            error_msg = traceback.format_exc()
            tk.messagebox.showerror("Error en 3D", f"El gráfico falló por esto:\n{str(e)}")
            print(error_msg)
    
    def show_summary_table(self):
        try:
            if not self.validate_and_update_params(): 
                return

            # Crear ventana emergente
            top = ctk.CTkToplevel(self)
            top.title("Tabla de Resultados Numéricos")
            top.geometry("700x500")
            top.lift()

            caso = int(self.caso_var.get())
            titulo = "Mantenimiento de Presión" if caso == 1 else "Frontera Impermeable"
            
            lbl_title = ctk.CTkLabel(top, text=f"Resultados Tabulados - {titulo}", font=ctk.CTkFont(size=16, weight="bold"))
            lbl_title.pack(pady=15)

            # Contenedor para la tabla y el scrollbar
            frame_tabla = ctk.CTkFrame(top)
            frame_tabla.pack(fill="both", expand=True, padx=20, pady=(0, 20))

            # Configurar Treeview (Tabla)
            columns = ("Tiempo [días]", "Distancia [ft]", "Presión [psia]", "Gasto [STB/D]")
            tree = ttk.Treeview(frame_tabla, columns=columns, show="headings", height=15)
            
            # Darle formato a los colores de la tabla para que coincida con el tema
            style = ttk.Style()
            style.theme_use("default")
            is_dark = ctk.get_appearance_mode() == "Dark"
            bg_col = "#2b2b2b" if is_dark else "#ffffff"
            fg_col = "white" if is_dark else "black"
            
            style.configure("Treeview", background=bg_col, foreground=fg_col, fieldbackground=bg_col, rowheight=25)
            style.configure("Treeview.Heading", font=('Arial', 10, 'bold'), background="#34495e", foreground="white")
            style.map('Treeview', background=[('selected', '#3498db')])

            # Crear los encabezados
            for col in columns:
                tree.heading(col, text=col)
                tree.column(col, anchor="center", width=150)
            
            # --- Generar los datos para la tabla ---
            # Evaluaremos los tiempos principales y cortaremos la longitud en 5 tramos (Delta x)
            tiempos = [0.01, 0.1, 1, 10, 100, 1000]
            distancias = np.linspace(0, prm.L, 6) # Esto calcula puntos cada Delta x unidades

            for t in tiempos:
                q = q_mantenimiento(t) if caso == 1 else q_impermeable(t)
                for x in distancias:
                    p = p_mantenimiento(x, t) if caso == 1 else p_impermeable(x, t)
                    
                    # Insertar fila en la tabla
                    tree.insert("", "end", values=(f"{t}", f"{x:.1f}", f"{p:.2f}", f"{q:.2f}"))

            # Empaquetar tabla y agregar barra de desplazamiento
            scrollbar = ttk.Scrollbar(frame_tabla, orient="vertical", command=tree.yview)
            tree.configure(yscrollcommand=scrollbar.set)
            
            scrollbar.pack(side="right", fill="y")
            tree.pack(side="left", fill="both", expand=True)

        except Exception as e:
            import traceback
            error_msg = traceback.format_exc()
            tk.messagebox.showerror("Error en Tabla", f"Ocurrió un error al generar la tabla:\n{str(e)}")
            print(error_msg)
            
if __name__ == "__main__":
    app = App()
    app.mainloop()