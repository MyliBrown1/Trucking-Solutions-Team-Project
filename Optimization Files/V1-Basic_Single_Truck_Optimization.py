"""Small single-truck load optimizer with a Tkinter input window.

Run: python basic_truck_optimizer_window.py
No third-party packages required (Tkinter ships with most Python installs).
"""
import tkinter as tk
from tkinter import ttk, messagebox

MAX_GROSS_WEIGHT = 80000
MAX_CARGO_WEIGHT = 44000


def calculate():
    try:
        tare = float(tare_entry.get().replace(',', ''))
        if tare < 0 or tare >= MAX_GROSS_WEIGHT:
            raise ValueError('Truck tare must be at least 0 and less than 80,000 lb.')

        materials = []
        for index, fields in enumerate(material_rows, start=1):
            name = fields['name'].get().strip()
            price_text = fields['price'].get().strip()
            ordered_text = fields['ordered'].get().strip()
            inventory_text = fields['inventory'].get().strip()

            # An entirely blank row can be skipped.
            if not any((name, price_text, ordered_text, inventory_text)):
                continue
            if not all((name, price_text, ordered_text, inventory_text)):
                raise ValueError(f'Material row {index}: fill in every field or leave the whole row blank.')

            price = float(price_text.replace(',', ''))
            ordered = float(ordered_text.replace(',', ''))
            inventory = float(inventory_text.replace(',', ''))
            if min(price, ordered, inventory) < 0:
                raise ValueError(f'Material row {index}: prices and weights cannot be negative.')
            materials.append({'name': name, 'price': price, 'ordered': ordered, 'inventory': inventory})

        if not materials:
            raise ValueError('Enter at least one material.')
    except ValueError as error:
        messagebox.showerror('Check your inputs', str(error))
        return

    capacity = min(MAX_GROSS_WEIGHT - tare, MAX_CARGO_WEIGHT)
    remaining_capacity = capacity
    total_ordered = sum(material['ordered'] for material in materials)
    total_loaded = 0
    total_value = 0

    # Sort expensive materials first, but never exceed the order, inventory or truck capacity.
    materials.sort(key=lambda material: material['price'], reverse=True)
    lines = [
        'SINGLE-TRUCK PACKING LIST',
        '=' * 60,
        f'Truck tare: {tare:,.0f} lb',
        f'Available cargo capacity: {capacity:,.0f} lb',
        '',
    ]
    for material in materials:
        available = min(material['ordered'], material['inventory'])
        loaded = min(available, remaining_capacity)
        remaining_capacity -= loaded
        total_loaded += loaded
        total_value += loaded * material['price']
        unfulfilled = material['ordered'] - loaded
        lines.append(f"{material['name']}  (${material['price']:.2f}/lb)")
        lines.append(f'   Load: {loaded:,.0f} lb | Still needed: {unfulfilled:,.0f} lb')

    lines += [
        '',
        '-' * 60,
        f'Total cargo: {total_loaded:,.0f} lb',
        f'Estimated gross: {tare + total_loaded:,.0f} lb',
        f'Unused truck capacity: {remaining_capacity:,.0f} lb',
        f'Order fulfilled: {total_loaded / total_ordered * 100:.1f}%' if total_ordered else 'Order fulfilled: N/A (nothing ordered)',
        f'Estimated loaded material value: ${total_value:,.2f}',
    ]
    result_box.configure(state='normal')
    result_box.delete('1.0', tk.END)
    result_box.insert('1.0', '\n'.join(lines))
    result_box.configure(state='disabled')


root = tk.Tk()
root.title('Basic Truck Load Optimizer — One Truck')
root.geometry('790x710')
root.minsize(700, 610)

frame = ttk.Frame(root, padding=16)
frame.pack(fill='both', expand=True)
ttk.Label(frame, text='Customer Order & Truck Inputs', font=('Segoe UI', 16, 'bold')).pack(anchor='w')
ttk.Label(frame, text='Enter the truck tare and up to 3 materials. Leave unused material rows completely blank.').pack(anchor='w', pady=(3, 12))

truck_frame = ttk.Frame(frame)
truck_frame.pack(fill='x', pady=(0, 10))
ttk.Label(truck_frame, text='Truck tare (lb):').pack(side='left')
tare_entry = ttk.Entry(truck_frame, width=15)
tare_entry.insert(0, '35000')
tare_entry.pack(side='left', padx=8)
ttk.Label(truck_frame, text='Gross limit: 80,000 lb    |    Cargo planning cap: 44,000 lb').pack(side='left', padx=12)

entry_frame = ttk.Frame(frame)
entry_frame.pack(fill='x')
columns = [('Material name', 22), ('Price / lb ($)', 14), ('Ordered (lb)', 16), ('Inventory (lb)', 16)]
for column, (heading, _) in enumerate(columns):
    ttk.Label(entry_frame, text=heading, font=('Segoe UI', 9, 'bold')).grid(row=0, column=column, padx=4, pady=5, sticky='w')

example_rows = [
    ('Bare MLC', '1.18', '20000', '20000'),
    ('PTD MLC', '1.03', '18000', '18000'),
    ('6061 Chips', '0.94', '12000', '12000'),
]
material_rows = []
for row_number, values in enumerate(example_rows, start=1):
    row = {}
    for column, (key, width) in enumerate(zip(('name', 'price', 'ordered', 'inventory'), (22, 14, 16, 16))):
        entry = ttk.Entry(entry_frame, width=width)
        entry.insert(0, values[column])
        entry.grid(row=row_number, column=column, padx=4, pady=5, sticky='we')
        row[key] = entry
    material_rows.append(row)

ttk.Button(frame, text='Calculate Packing List', command=calculate).pack(anchor='w', pady=(12, 10))
ttk.Label(frame, text='Recommended Packing List', font=('Segoe UI', 13, 'bold')).pack(anchor='w')
result_box = tk.Text(frame, height=18, font=('Consolas', 10), wrap='word', state='disabled')
result_box.pack(fill='both', expand=True, pady=(7, 0))

root.mainloop()
