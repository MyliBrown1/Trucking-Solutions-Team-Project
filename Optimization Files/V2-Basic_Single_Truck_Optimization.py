"""Trucking Solutions - Version 10 (standard-library Tkinter only).
One truck; individual boxes/bales/pallets with actual net and packaging tare.
Run: python basic_truck_optimizer_window_v10.py
"""
import math
import tkinter as tk
from datetime import date
from tkinter import ttk, messagebox

MAX_GROSS = 80000.0
METHODS = ('Bales loose', 'Bales on pallets', 'Boxes', 'Pallets', 'Barrel', 'Tote', 'Loose (floor)')
BALE_METHODS = ('Bales loose', 'Bales on pallets')
CONTAINER_LABELS = {
    'Bales loose': 'BALE', 'Bales on pallets': 'PLT',
    'Boxes': 'BOX', 'Pallets': 'PLT', 'Barrel': 'BARREL',
    'Tote': 'TOTE', 'Loose (floor)': 'LOOSE'
}


def optimize(tare, cargo_limit, materials):
    """Select complete units: bale methods first, then by material price.

    Each unit has actual NET material pounds and TARE packaging pounds.
    Only complete units are selected; units too heavy to fit are skipped.
    Price values apply to NET material only. This is a greedy heuristic,
    not a proof of a globally optimal mix of indivisible units.
    """
    for label, val in [('Truck tare', tare), ('Cargo limit', cargo_limit)]:
        if not math.isfinite(val) or val < 0:
            raise ValueError(f'{label} must be a nonnegative number.')
    if tare >= MAX_GROSS or cargo_limit <= 0:
        raise ValueError('Tare must be below 80,000 lb and cargo limit must be positive.')
    if not materials:
        raise ValueError('Add at least one material.')
    ticket_ids = set()
    for mat in materials:
        name = mat['name'].strip()
        ticket = mat['ticket'].strip()
        if not name or not ticket:
            raise ValueError('Every material needs a name and ticket number.')
        if len(ticket) != 6 or not ticket.isascii() or not ticket.isdigit():
            raise ValueError(f'{name}: TKT number must contain exactly six digits (example: 240101).')
        if ticket in ticket_ids:
            raise ValueError(f'Duplicate material ticket: {ticket}')
        ticket_ids.add(ticket)
        for key in ('price', 'ordered', 'inventory'):
            value = mat[key]
            if not math.isfinite(value) or value < 0:
                raise ValueError(f'{name}: {key} must be nonnegative.')
        if mat['method'] not in METHODS:
            raise ValueError(f'{name}: invalid loading method.')
        for unit in mat['units']:
            container = unit['id'].strip()
            if container != CONTAINER_LABELS[mat['method']]:
                raise ValueError(f'{name}: container must be {CONTAINER_LABELS[mat["method"]]}.')
            for key in ('net', 'tare'):
                if not math.isfinite(unit[key]) or unit[key] < 0:
                    raise ValueError(f'{container}: {key} must be nonnegative.')
            if unit['net'] <= 0:
                raise ValueError(f'{container}: net weight must be greater than zero.')
    capacity = min(MAX_GROSS - tare, cargo_limit)
    remaining = capacity
    result = []
    for mat in sorted(materials, key=lambda m: (0 if m['method'] in BALE_METHODS else 1, -m['price'])):
        accepted = []
        loaded_net = 0.0
        loaded_tare = 0.0
        for unit in mat['units']:
            # All-or-nothing loading: no partial box/bale/pallet.
            gross = unit['net'] + unit['tare']
            if (unit['net'] <= mat['ordered'] - loaded_net + 1e-7
                and unit['net'] <= mat['inventory'] - loaded_net + 1e-7
                and gross <= remaining + 1e-7):
                accepted.append({**unit, 'gross': gross})
                loaded_net += unit['net']
                loaded_tare += unit['tare']
                remaining = max(0, remaining - gross)
        unfulfilled = max(0, mat['ordered'] - loaded_net)
        result.append({**mat, 'selected': accepted,
                       'loaded': loaded_net, 'tare_loaded': loaded_tare,
                       'gross_loaded': loaded_net + loaded_tare,
                       'unfulfilled': unfulfilled,
                       'inventory_left': mat['inventory'] - loaded_net,
                       'load_value': loaded_net * mat['price'],
                       'unfulfilled_value': unfulfilled * mat['price']})
    totals = {
        'net': sum(r['loaded'] for r in result),
        'packaging': sum(r['tare_loaded'] for r in result),
        'requested': sum(r['ordered'] for r in result),
        'unfulfilled': sum(r['unfulfilled'] for r in result),
        'inventory_left': sum(r['inventory_left'] for r in result),
        'value': sum(r['load_value'] for r in result),
        'unfulfilled_value': sum(r['unfulfilled_value'] for r in result),
        'capacity': capacity, 'capacity_left': remaining}
    totals['cargo_gross'] = totals['net'] + totals['packaging']
    totals['truck_gross'] = tare + totals['cargo_gross']
    totals['fulfillment'] = 100 * totals['net'] / totals['requested'] if totals['requested'] else 0
    return result, totals


def lb(n):
    return f'{n:,.1f}'


def center_window(win, width, height):
    win.update_idletasks()
    sw, sh = win.winfo_screenwidth(), win.winfo_screenheight()
    width = min(width, max(580, sw - 90))
    height = min(height, max(400, sh - 120))
    x, y = max(0, (sw - width)//2), max(0, (sh - height)//2)
    win.geometry(f'{width}x{height}+{x}+{y}')


def set_wheel(canvas, target):
    def wheel(event):
        if event.delta:
            canvas.yview_scroll(-int(event.delta / 120) or (-1 if event.delta > 0 else 1), 'units')
        return 'break'
    target.bind('<MouseWheel>', wheel)
    target.bind('<Button-4>', lambda e: canvas.yview_scroll(-1, 'units'))
    target.bind('<Button-5>', lambda e: canvas.yview_scroll(1, 'units'))


class App:
    def __init__(self, root):
        self.root = root
        self.materials = []
        root.title('Trucking Solutions - Load Entry (v10)')
        center_window(root, 1270, 760)
        root.minsize(820, 500)
        shell = ttk.Frame(root, padding=12)
        shell.pack(fill='both', expand=True)
        ttk.Label(shell, text='Single-Truck Load Optimizer', font=('Segoe UI', 18, 'bold')).pack(anchor='w')
        ttk.Label(shell, text='Add materials and their individual boxes, bales, pallets, barrels, or totes. Each container has a measured net and packaging tare.').pack(anchor='w', pady=(2, 10))
        details_frame = ttk.LabelFrame(shell, text='Shipment details', padding=8)
        details_frame.pack(fill='x', pady=(0, 9))
        self.details = {}
        fields = [('Date', date.today().isoformat()), ('Received From', 'Sample Warehouse'),
                  ('Shipped To', 'Sample Customer'), ('Invoice No.', 'INV-1001'),
                  ('Contract No.', 'CON-1001'), ('Delivery No.', 'DEL-1001')]
        for i, (label, default) in enumerate(fields):
            ttk.Label(details_frame, text=label).grid(row=(i//3)*2, column=i%3, sticky='w', padx=5)
            entry = ttk.Entry(details_frame)
            entry.insert(0, default)
            entry.grid(row=(i//3)*2+1, column=i%3, sticky='ew', padx=5, pady=(0, 5))
            self.details[label] = entry
        for i in range(3): details_frame.columnconfigure(i, weight=1)
        truck_frame = ttk.LabelFrame(shell, text='Truck weights (lb)', padding=8)
        truck_frame.pack(fill='x', pady=(0, 9))
        ttk.Label(truck_frame, text='Empty truck tare').pack(side='left')
        self.tare = ttk.Entry(truck_frame, width=14)
        self.tare.insert(0, '35000')
        self.tare.pack(side='left', padx=(6, 20))
        ttk.Label(truck_frame, text='Cargo planning limit').pack(side='left')
        self.cargo = ttk.Entry(truck_frame, width=14)
        self.cargo.insert(0, '44000')
        self.cargo.pack(side='left', padx=(6, 20))
        ttk.Label(truck_frame, text='Gross weight hard limit: 80,000 lb').pack(side='left')
        ttk.Label(shell, text='Materials (click “Edit units” for each box/bale/pallet)', font=('Segoe UI', 11, 'bold')).pack(anchor='w')
        table_frame = ttk.Frame(shell)
        table_frame.pack(fill='both', expand=True, pady=(5, 5))
        self.mat_canvas = tk.Canvas(table_frame, highlightthickness=0)
        vs = ttk.Scrollbar(table_frame, orient='vertical', command=self.mat_canvas.yview)
        hs = ttk.Scrollbar(table_frame, orient='horizontal', command=self.mat_canvas.xview)
        self.mat_canvas.configure(yscrollcommand=vs.set, xscrollcommand=hs.set)
        self.mat_canvas.grid(row=0, column=0, sticky='nsew')
        vs.grid(row=0, column=1, sticky='ns')
        hs.grid(row=1, column=0, sticky='ew')
        table_frame.rowconfigure(0, weight=1)
        table_frame.columnconfigure(0, weight=1)
        self.mat_inner = ttk.Frame(self.mat_canvas, padding=7)
        self.mat_canvas.create_window((0, 0), window=self.mat_inner, anchor='nw')
        self.mat_inner.bind('<Configure>', lambda e: self.mat_canvas.configure(scrollregion=self.mat_canvas.bbox('all')))
        headings = ('TKT number (6 digits)', 'Material', 'Method', 'Price/lb', 'Ordered NET', 'Inventory NET', 'Individual units', '')
        for j, heading in enumerate(headings):
            ttk.Label(self.mat_inner, text=heading, font=('Segoe UI', 9, 'bold')).grid(row=0, column=j, padx=5, sticky='w')
        bar = ttk.Frame(shell)
        bar.pack(fill='x', pady=6)
        ttk.Button(bar, text='+ Add Material', command=self.add_material).pack(side='left')
        ttk.Button(bar, text='Create Packing List', command=self.calculate).pack(side='left', padx=12)
        ttk.Label(shell, text='Prototype only: verify actual tare, axle weights, securement, and certified scale measurements before shipment.', foreground='#a34b15').pack(anchor='w')
        self.add_material(('240101', 'Bare MLC', 'Bales loose', '1.18', '20000', '20000'),
                          [{'id':'BALE','net':12000,'tare':0},{'id':'BALE','net':8000,'tare':0}])
        self.add_material(('240102', 'PTD MLC', 'Bales on pallets', '1.03', '18000', '18000'),
                          [{'id':'PLT','net':9000,'tare':250},{'id':'PLT','net':9000,'tare':250}])
        self.add_material(('240103', '6061 Chips', 'Boxes', '0.94', '12000', '12000'),
                          [{'id':'BOX','net':6000,'tare':150},{'id':'BOX','net':6000,'tare':150}])

    def add_material(self, values=None, units=None):
        values = values or ('', '', 'Loose (floor)', '', '', '')
        rec = {'widgets':[], 'units':list(units or [])}
        for j, value in enumerate(values):
            if j == 2:
                widget = ttk.Combobox(self.mat_inner, values=METHODS, state='readonly', width=18)
                widget.set(value)
            else:
                widget = ttk.Entry(self.mat_inner, width=20 if j == 1 else 15)
                widget.insert(0, value)
            widget.grid(row=len(self.materials)+1, column=j, padx=4, pady=5)
            rec['widgets'].append(widget)
        rec['edit'] = ttk.Button(self.mat_inner, text=f'Edit units ({len(rec["units"])})',
                                 command=lambda r=rec:self.edit_units(r))
        rec['edit'].grid(row=len(self.materials)+1, column=6, padx=4)
        rec['remove'] = ttk.Button(self.mat_inner, text='X', width=3, command=lambda r=rec:self.remove_material(r))
        rec['remove'].grid(row=len(self.materials)+1, column=7, padx=4)
        self.materials.append(rec)

    def remove_material(self, rec):
        for w in rec['widgets']+[rec['edit'],rec['remove']]: w.destroy()
        self.materials.remove(rec)
        for i, r in enumerate(self.materials,1):
            for w in r['widgets']+[r['edit'],r['remove']]: w.grid_configure(row=i)

    def edit_units(self, rec):
        popup = tk.Toplevel(self.root)
        popup.title('Individual Containers / Bales / Pallets / Barrels / Totes')
        center_window(popup, 735, 525)
        popup.minsize(540, 350)
        popup.transient(self.root)
        body = ttk.Frame(popup, padding=12)
        body.pack(fill='both', expand=True)
        name = rec['widgets'][1].get().strip() or 'New material'
        ttk.Label(body, text=f'Individual units — {name}', font=('Segoe UI', 13, 'bold')).pack(anchor='w')
        ttk.Label(body, text='Each row represents one unit. Container label is automatic; NET is material and TARE is packaging.').pack(anchor='w', pady=(4,8))
        holder = ttk.Frame(body)
        holder.pack(fill='both', expand=True)
        table = ttk.Treeview(holder, columns=('id','gross','tare','net'), show='headings', selectmode='browse')
        for col, title, wid in [('id','Container type',200),('gross','GROSS (lb)',130),('tare','TARE (lb)',130),('net','NET (lb)',130)]:
            table.heading(col, text=title)
            table.column(col, width=wid, anchor='w' if col=='id' else 'e')
        sb = ttk.Scrollbar(holder, orient='vertical', command=table.yview)
        table.configure(yscrollcommand=sb.set)
        table.pack(side='left', fill='both', expand=True)
        sb.pack(side='right', fill='y')
        container_label = CONTAINER_LABELS[rec['widgets'][2].get()]
        working = [{'id': container_label, 'net': u['net'], 'tare': u['tare']} for u in rec['units']]
        def refresh():
            table.delete(*table.get_children())
            for index,u in enumerate(working):
                table.insert('', 'end', iid=str(index), values=(u['id'],lb(u['net']+u['tare']),lb(u['tare']),lb(u['net'])))
        refresh()
        editbar = ttk.LabelFrame(body, text='Add / update unit', padding=8)
        editbar.pack(fill='x', pady=8)
        entries = {}
        ttk.Label(editbar, text=f'Container: {container_label} (automatic)').grid(row=0,column=0,columnspan=3,sticky='w',padx=4,pady=(0,5))
        for i, label in enumerate(['GROSS (lb)', 'TARE (lb)', 'NET (lb)']):
            ttk.Label(editbar, text=label).grid(row=1,column=i,sticky='w',padx=4)
            field = ttk.Entry(editbar, state='readonly' if label == 'GROSS (lb)' else 'normal')
            field.grid(row=2,column=i,sticky='ew',padx=4)
            entries[label] = field
            editbar.columnconfigure(i,weight=1)
        entries['TARE (lb)'].insert(0,'0')
        def update_gross(*_):
            try:
                net = float(entries['NET (lb)'].get().replace(',', ''))
                tare = float(entries['TARE (lb)'].get().replace(',', ''))
                display = lb(net + tare) if math.isfinite(net + tare) else ''
            except ValueError:
                display = ''
            gross_entry = entries['GROSS (lb)']
            gross_entry.configure(state='normal')
            gross_entry.delete(0, 'end')
            gross_entry.insert(0, display)
            gross_entry.configure(state='readonly')
        for weight_field in ('TARE (lb)', 'NET (lb)'):
            entries[weight_field].bind('<KeyRelease>', update_gross)
        selected = [None]
        def choose(event=None):
            sel=table.selection()
            if not sel: return
            selected[0]=int(sel[0])
            u=working[selected[0]]
            for key,value in [('TARE (lb)',str(u['tare'])),('NET (lb)',str(u['net']))]:
                entries[key].delete(0,'end');entries[key].insert(0,value)
            update_gross()
        table.bind('<<TreeviewSelect>>', choose)
        def store():
            try:
                u={'id':container_label, 'net':float(entries['NET (lb)'].get().replace(',','')),
                   'tare':float(entries['TARE (lb)'].get().replace(',',''))}
                if any(not math.isfinite(u[k]) for k in ('net','tare')) or u['net'] <= 0 or u['tare'] < 0:
                    raise ValueError('Supply a positive NET and nonnegative TARE weight.')
                if selected[0] is None: working.append(u)
                else: working[selected[0]]=u
                selected[0]=None
                for key in ('TARE (lb)', 'NET (lb)'): entries[key].delete(0,'end')
                entries['TARE (lb)'].insert(0,'0')
                update_gross()
                refresh()
            except ValueError as exc:
                messagebox.showerror('Invalid unit', str(exc), parent=popup)
        def remove():
            sel=table.selection()
            if sel: working.pop(int(sel[0]));selected[0]=None;refresh()
        buttons=ttk.Frame(body)
        buttons.pack(fill='x')
        ttk.Button(buttons,text='Add / Update Unit',command=store).pack(side='left')
        ttk.Button(buttons,text='Remove Selected',command=remove).pack(side='left',padx=8)
        def save():
            rec['units']=working
            rec['edit'].configure(text=f'Edit units ({len(working)})')
            popup.destroy()
        ttk.Button(buttons,text='Save Units',command=save).pack(side='right')
        ttk.Button(buttons,text='Cancel',command=popup.destroy).pack(side='right',padx=8)

    def calculate(self):
        try:
            tare=float(self.tare.get().replace(',',''))
            cargo=float(self.cargo.get().replace(',',''))
            mats=[]
            for i, rec in enumerate(self.materials,1):
                vals=[w.get().strip() for w in rec['widgets']]
                if not any(vals[j] for j in (0,1,3,4,5)):continue
                if any(not vals[j] for j in (0,1,3,4,5)):
                    raise ValueError(f'Material row {i}: complete all material fields.')
                if not rec['units']:
                    raise ValueError(f'Material row {i}: add individual containers using Edit units.')
                try: price,ordered,inventory=[float(vals[j].replace(',','')) for j in (3,4,5)]
                except ValueError: raise ValueError(f'Material row {i}: prices and weights must be numeric.') from None
                mats.append(dict(ticket=vals[0],name=vals[1],method=vals[2],price=price,ordered=ordered,inventory=inventory,units=[{**u, 'id': CONTAINER_LABELS[vals[2]]} for u in rec['units']]))
            rows,totals=optimize(tare,cargo,mats)
            details={key:entry.get().strip() for key,entry in self.details.items()}
        except ValueError as exc:
            messagebox.showerror('Check inputs',str(exc),parent=self.root)
            return
        self.show_document(details,rows,totals,tare)

    def show_document(self, details, rows, totals, tare):
        win=tk.Toplevel(self.root)
        win.title('Record of Shipment / Packing List')
        center_window(win, 1140, 780)
        win.minsize(600, 420)
        win.configure(bg='#dee5ee')
        toolbar=ttk.Frame(win,padding=7)
        toolbar.pack(fill='x')
        ttk.Label(toolbar,text='Packing List Preview',font=('Segoe UI',12,'bold')).pack(side='left')
        ttk.Button(toolbar,text='Fit to Screen',command=lambda:center_window(win,1140,780)).pack(side='right',padx=5)
        ttk.Button(toolbar,text='Close',command=win.destroy).pack(side='right',padx=5)
        viewport=ttk.Frame(win)
        viewport.pack(fill='both',expand=True,padx=8,pady=(0,8))
        canvas=tk.Canvas(viewport,bg='#dee5ee',highlightthickness=0)
        vscroll=ttk.Scrollbar(viewport,orient='vertical',command=canvas.yview)
        hscroll=ttk.Scrollbar(viewport,orient='horizontal',command=canvas.xview)
        canvas.configure(yscrollcommand=vscroll.set,xscrollcommand=hscroll.set)
        canvas.grid(row=0,column=0,sticky='nsew')
        vscroll.grid(row=0,column=1,sticky='ns')
        hscroll.grid(row=1,column=0,sticky='ew')
        viewport.grid_rowconfigure(0,weight=1)
        viewport.grid_columnconfigure(0,weight=1)
        paper=tk.Frame(canvas,bg='white',padx=28,pady=24,bd=1,relief='solid')
        canvas.create_window((8,8),window=paper,anchor='nw')
        paper.bind('<Configure>',lambda e:canvas.configure(scrollregion=canvas.bbox('all')))
        def doc_label(parent,text,**opts):
            return tk.Label(parent,text=text,bg='white',fg=opts.pop('fg','#202b3b'),**opts)
        doc_label(paper,'RECORD OF SHIPMENT / RECEIPT',font=('Segoe UI',19,'bold')).pack(pady=(0,4))
        doc_label(paper,'SAMPLE SHIPPING FACILITY  •  Planning copy',font=('Segoe UI',10)).pack(pady=(0,20))
        info=tk.Frame(paper,bg='white')
        info.pack(fill='x',pady=(0,15))
        for i,key in enumerate(('Date','Received From','Shipped To','Invoice No.','Contract No.','Delivery No.')):
            doc_label(info,f'{key}:',font=('Segoe UI',10,'bold'),anchor='w',width=17).grid(row=i//2,column=(i%2)*2,sticky='w',pady=5)
            doc_label(info,details[key] or '—',font=('Segoe UI',10),anchor='w',width=25).grid(row=i//2,column=(i%2)*2+1,sticky='w',padx=(0,18),pady=5)
        doc_label(paper,'CONTAINERS / ITEMS / WEIGHTS  —  lb',font=('Segoe UI',11,'bold'),anchor='w').pack(fill='x',pady=(8,7))
        grid=tk.Frame(paper,bg='white',highlightbackground='#9eacbc',highlightthickness=1)
        grid.pack(fill='x')
        headers=('Container','Ticket Number','Item / Material','Gross','Tare','Net')
        widths=(16,17,27,12,12,12)
        def row_cells(vals,kind='normal'):
            idx=row_cells.counter
            row_cells.counter+=1
            background=('#e5eef8' if kind in ('header','subtotal','grand') else
                        '#f4f7fb' if idx%2==0 else 'white')
            for col, val in enumerate(vals):
                cell=tk.Label(grid,text=str(val),bg=background,fg='#1b324b',width=widths[col],
                              font=('Segoe UI',9,'bold' if kind!='normal' else 'normal'),
                              anchor='w' if col in (0,1,2) else 'e',padx=7,pady=6,
                              borderwidth=1,relief='solid')
                cell.grid(row=idx,column=col,sticky='nsew')
        row_cells.counter=0
        row_cells(headers,'header')
        # These names are display-only; editing them does not recalculate weights.
        display_names = {mat['ticket']: mat['name'] for mat in rows}
        name_labels = []
        for mat in rows:
            if not mat['selected']:
                continue
            mat_heading_row = row_cells.counter
            row_cells(('', '', f"{display_names[mat['ticket']]} ({mat['method']})", '', '', ''), 'subtotal')
            name_labels.append((mat['ticket'], mat_heading_row, 'heading', mat['method']))
            for u in mat['selected']:
                unit_row = row_cells.counter
                row_cells((u['id'], mat['ticket'], display_names[mat['ticket']], lb(u['gross']), lb(u['tare']), lb(u['net'])))
                name_labels.append((mat['ticket'], unit_row, 'unit', mat['method']))
            row_cells(('', '', 'MATERIAL TOTAL', lb(mat['gross_loaded']), lb(mat['tare_loaded']), lb(mat['loaded'])), 'subtotal')
        row_cells(('', '', 'SHIPMENT TOTAL', lb(totals['cargo_gross']), lb(totals['packaging']), lb(totals['net'])), 'grand')

        def edit_display_names():
            editor = tk.Toplevel(win)
            editor.title('Edit displayed material names')
            center_window(editor, 560, min(610, 150 + 48 * len(display_names)))
            editor.transient(win)
            outer = ttk.Frame(editor, padding=15)
            outer.pack(fill='both', expand=True)
            ttk.Label(outer, text='Edit packing-list item names', font=('Segoe UI', 13, 'bold')).pack(anchor='w')
            ttk.Label(outer, text='Names only. Ticket numbers, weights, values, and allocations will not change.', wraplength=510).pack(anchor='w', pady=(5, 12))
            listing = ttk.Frame(outer)
            listing.pack(fill='both', expand=True)
            entries = {}
            for i, (ticket, original) in enumerate(display_names.items()):
                ttk.Label(listing, text=ticket, width=20).grid(row=i, column=0, sticky='w', pady=5)
                entry = ttk.Entry(listing, width=38)
                entry.insert(0, original)
                entry.grid(row=i, column=1, sticky='ew', pady=5)
                entries[ticket] = entry
            listing.columnconfigure(1, weight=1)
            buttons = ttk.Frame(outer)
            buttons.pack(fill='x', pady=(12, 0))
            def apply_names():
                names = {ticket: entry.get().strip() for ticket, entry in entries.items()}
                if not all(names.values()):
                    messagebox.showerror('Missing item name', 'Each item needs a name.', parent=editor)
                    return
                display_names.update(names)
                for ticket, row_index, kind, method in name_labels:
                    # Find cell by its grid position, so only the Item column changes.
                    for child in grid.grid_slaves(row=row_index, column=2):
                        label = f"{display_names[ticket]} ({method})" if kind == 'heading' else display_names[ticket]
                        child.configure(text=label)
                editor.destroy()
            ttk.Button(buttons, text='Save Names', command=apply_names).pack(side='right')
            ttk.Button(buttons, text='Cancel', command=editor.destroy).pack(side='right', padx=8)
            editor.grab_set()

        ttk.Button(toolbar, text='Edit Item Names', command=edit_display_names).pack(side='right', padx=5)
        summary=tk.Frame(paper,bg='white')
        summary.pack(fill='x',pady=(18,6))
        notes=[f"Truck empty tare: {lb(tare)} lb    |    Planned gross truck weight: {lb(totals['truck_gross'])} lb",
               f"Allowed cargo: {lb(totals['capacity'])} lb    |    Unused capacity: {lb(totals['capacity_left'])} lb",
               f"TOTAL LOAD VALUE: ${totals['value']:,.2f}    |    UNFULFILLED VALUE: ${totals['unfulfilled_value']:,.2f}",
               f"Unfulfilled order: {lb(totals['unfulfilled'])} lb    |    Remaining inventory: {lb(totals['inventory_left'])} lb",
               f"Order fulfillment: {totals['fulfillment']:.1f}%"]
        for i,note in enumerate(notes):
            doc_label(summary,note,font=('Segoe UI',10,'bold' if i==2 else 'normal'),anchor='w').pack(anchor='w',pady=3)
        doc_label(paper,'Net = customer material weight. Tare = packaging. Gross = net + tare.',font=('Segoe UI',9),anchor='w').pack(anchor='w',pady=(12,2))
        doc_label(paper,'PLANNING ESTIMATE — verify actual weights, legal axle restrictions and load securement.',font=('Segoe UI',9),fg='#a34b15').pack(anchor='w',pady=(2,6))
        # Hover scrolling applies to the document and its labels.
        def bind_all_descendants(widget):
            set_wheel(canvas,widget)
            for child in widget.winfo_children():bind_all_descendants(child)
        bind_all_descendants(paper)
        win.focus_set()


if __name__=='__main__':
    root=tk.Tk()
    App(root)
    root.mainloop()
