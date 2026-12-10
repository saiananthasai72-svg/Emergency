import { useState } from "react";
import { AlertTriangle, Edit3, Package, Plus, Search, Trash2 } from "lucide-react";
import { apiRequest } from "../api/client";
import { useToast } from "../context/ToastContext";

const CATEGORIES = [
  "Food packets",
  "Drinking water",
  "Medicines",
  "First-aid kits",
  "Blankets",
  "Clothes",
  "Emergency equipment",
];

export function SuppliesPage({ suppliesData, suppliers, onRefresh, user }) {
  const { addToast } = useToast();
  const [search, setSearch] = useState("");
  const [catFilter, setCatFilter] = useState("");
  const [lowOnly, setLowOnly] = useState(false);
  const [editingItem, setEditingItem] = useState(null);
  const [showAdd, setShowAdd] = useState(false);
  const [form, setForm] = useState({
    supplier_id: user?.supplier_id || 1,
    category: "Food packets",
    item_name: "",
    quantity: 100,
    unit: "packets",
    min_threshold: 50,
  });

  const canModify = (supplierId) =>
    user?.role === "Admin" ||
    (user?.role === "Supplier" && (user?.supplier_id || 1) === supplierId);

  const supplies = (suppliesData?.supplies || []).filter((item) => {
    if (catFilter && item.category !== catFilter) return false;
    if (lowOnly && item.quantity > item.min_threshold) return false;
    if (search.trim()) {
      const q = search.toLowerCase();
      return (
        item.item_name.toLowerCase().includes(q) ||
        item.category.toLowerCase().includes(q) ||
        item.supplier_name.toLowerCase().includes(q)
      );
    }
    return true;
  });

  const categoryTotals = suppliesData?.category_totals || {};

  const handleCreate = async (e) => {
    e.preventDefault();
    try {
      await apiRequest("/api/supplies", {
        method: "POST",
        body: JSON.stringify({
          ...form,
          supplier_id: Number(form.supplier_id),
          quantity: Number(form.quantity),
          min_threshold: Number(form.min_threshold),
        }),
      });
      addToast("Supply item added to depot inventory");
      setForm({ ...form, item_name: "", quantity: 100 });
      setShowAdd(false);
      onRefresh();
    } catch (err) {
      addToast(err.message, "error");
    }
  };

  const handleUpdate = async (e) => {
    e.preventDefault();
    try {
      await apiRequest(`/api/supplies/${editingItem.id}`, {
        method: "PATCH",
        body: JSON.stringify({
          item_name: editingItem.item_name,
          category: editingItem.category,
          quantity: Number(editingItem.quantity),
          unit: editingItem.unit,
          min_threshold: Number(editingItem.min_threshold),
        }),
      });
      addToast("Supply inventory updated");
      setEditingItem(null);
      onRefresh();
    } catch (err) {
      addToast(err.message, "error");
    }
  };

  const handleDelete = async (id) => {
    if (!confirm("Delete this supply line item?")) return;
    try {
      await apiRequest(`/api/supplies/${id}`, { method: "DELETE" });
      addToast("Supply item deleted");
      onRefresh();
    } catch (err) {
      addToast(err.message, "error");
    }
  };

  return (
    <div className="space-y-6">
      {/* Category Summary Strip */}
      <div className="grid grid-cols-2 sm:grid-cols-4 lg:grid-cols-7 gap-3">
        {CATEGORIES.map((cat) => (
          <button
            key={cat}
            onClick={() => setCatFilter(catFilter === cat ? "" : cat)}
            className={`p-3 rounded-2xl border text-left transition ${
              catFilter === cat
                ? "bg-orange-500 text-white border-orange-400"
                : "bg-navy-900 border-navy-700/80 text-slate-200 hover:bg-navy-800"
            }`}
          >
            <p className="text-[11px] font-semibold opacity-80 truncate">{cat}</p>
            <p className="mt-1 text-lg font-extrabold">
              {(categoryTotals[cat] ?? 0).toLocaleString()}
            </p>
          </button>
        ))}
      </div>

      {/* Filter + Add Bar */}
      <div className="rounded-2xl bg-navy-900 border border-navy-700/80 p-4 flex flex-col md:flex-row md:items-center justify-between gap-3">
        <div className="flex flex-wrap items-center gap-2.5 flex-1">
          <div className="relative flex-1 min-w-[200px] max-w-sm">
            <Search className="h-4 w-4 text-slate-400 absolute left-3 top-2.5" />
            <input
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Search supplies or depot..."
              className="w-full pl-9 pr-3 py-2 rounded-xl bg-navy-950 border border-navy-700 text-xs text-white focus:outline-none focus:ring-2 focus:ring-sky-500"
            />
          </div>
          <label className="inline-flex items-center gap-2 text-xs text-slate-300 cursor-pointer px-3 py-2 rounded-xl bg-navy-950 border border-navy-700">
            <input
              type="checkbox"
              checked={lowOnly}
              onChange={(e) => setLowOnly(e.target.checked)}
              className="rounded"
            />
            Low-Stock Only
          </label>
        </div>

        {(user?.role === "Admin" || user?.role === "Supplier") && (
          <button
            onClick={() => setShowAdd((s) => !s)}
            className="inline-flex items-center gap-1.5 px-4 py-2 rounded-xl bg-gradient-to-r from-red-600 to-orange-500 hover:from-red-500 hover:to-orange-400 text-white text-xs font-bold shadow-lg"
          >
            <Plus className="h-4 w-4" />
            {showAdd ? "Close Form" : "Add Supply Stock"}
          </button>
        )}
      </div>

      {/* Add Form */}
      {showAdd && (
        <form
          onSubmit={handleCreate}
          className="rounded-2xl bg-white text-navy-950 p-5 shadow-xl border border-slate-200 grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-6 gap-3 items-end"
        >
          <div>
            <label className="block text-xs font-semibold text-slate-600 mb-1">Depot</label>
            <select
              value={form.supplier_id}
              disabled={user?.role === "Supplier"}
              onChange={(e) => setForm({ ...form, supplier_id: e.target.value })}
              className="w-full px-3 py-2 rounded-xl border border-slate-300 text-xs bg-white"
            >
              {suppliers.map((s) => (
                <option key={s.id} value={s.id}>
                  {s.name}
                </option>
              ))}
            </select>
          </div>
          <div>
            <label className="block text-xs font-semibold text-slate-600 mb-1">Category</label>
            <select
              value={form.category}
              onChange={(e) => setForm({ ...form, category: e.target.value })}
              className="w-full px-3 py-2 rounded-xl border border-slate-300 text-xs bg-white"
            >
              {CATEGORIES.map((c) => (
                <option key={c}>{c}</option>
              ))}
            </select>
          </div>
          <div>
            <label className="block text-xs font-semibold text-slate-600 mb-1">Item Name</label>
            <input
              required
              value={form.item_name}
              onChange={(e) => setForm({ ...form, item_name: e.target.value })}
              placeholder="e.g. Emergency Water Cans"
              className="w-full px-3 py-2 rounded-xl border border-slate-300 text-xs"
            />
          </div>
          <div>
            <label className="block text-xs font-semibold text-slate-600 mb-1">Quantity & Unit</label>
            <div className="flex gap-1.5">
              <input
                required
                type="number"
                min={0}
                value={form.quantity}
                onChange={(e) => setForm({ ...form, quantity: e.target.value })}
                className="w-1/2 px-2.5 py-2 rounded-xl border border-slate-300 text-xs"
              />
              <input
                required
                value={form.unit}
                onChange={(e) => setForm({ ...form, unit: e.target.value })}
                className="w-1/2 px-2.5 py-2 rounded-xl border border-slate-300 text-xs"
              />
            </div>
          </div>
          <div>
            <label className="block text-xs font-semibold text-slate-600 mb-1">Min Threshold</label>
            <input
              required
              type="number"
              min={0}
              value={form.min_threshold}
              onChange={(e) => setForm({ ...form, min_threshold: e.target.value })}
              className="w-full px-3 py-2 rounded-xl border border-slate-300 text-xs"
            />
          </div>
          <button
            type="submit"
            className="py-2 px-4 rounded-xl bg-navy-900 hover:bg-navy-800 text-white text-xs font-bold"
          >
            Save Item
          </button>
        </form>
      )}

      {/* Inventory Table */}
      <div className="rounded-2xl bg-white text-navy-950 shadow-xl border border-slate-200 overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="bg-navy-900 text-slate-200 uppercase text-[11px]">
              <tr>
                <th className="px-4 py-3">Item</th>
                <th className="px-4 py-3">Category</th>
                <th className="px-4 py-3">Supplier Depot</th>
                <th className="px-4 py-3">Stock</th>
                <th className="px-4 py-3">Alert Level</th>
                <th className="px-4 py-3 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-200">
              {supplies.map((item) => {
                const isLow = item.quantity <= item.min_threshold;
                const editable = canModify(item.supplier_id);
                return (
                  <tr key={item.id} className="hover:bg-slate-50">
                    <td className="px-4 py-3 font-bold text-navy-950 flex items-center gap-2">
                      <Package className="h-4 w-4 text-navy-700 shrink-0" />
                      {item.item_name}
                    </td>
                    <td className="px-4 py-3">{item.category}</td>
                    <td className="px-4 py-3 text-slate-600">{item.supplier_name}</td>
                    <td className="px-4 py-3 font-extrabold">
                      {item.quantity} <span className="font-normal text-slate-500">{item.unit}</span>
                    </td>
                    <td className="px-4 py-3">
                      {isLow ? (
                        <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full bg-red-100 text-red-700 font-semibold">
                          <AlertTriangle className="h-3 w-3" /> Low (&le;{item.min_threshold})
                        </span>
                      ) : (
                        <span className="inline-flex items-center px-2 py-0.5 rounded-full bg-emerald-100 text-emerald-700 font-semibold">
                          Adequate
                        </span>
                      )}
                    </td>
                    <td className="px-4 py-3 text-right">
                      {editable ? (
                        <div className="inline-flex items-center gap-1.5">
                          <button
                            onClick={() => setEditingItem({ ...item })}
                            className="p-1.5 rounded-lg bg-slate-100 hover:bg-slate-200 text-navy-800"
                            title="Update stock"
                          >
                            <Edit3 className="h-3.5 w-3.5" />
                          </button>
                          <button
                            onClick={() => handleDelete(item.id)}
                            className="p-1.5 rounded-lg bg-red-50 hover:bg-red-100 text-red-600"
                            title="Delete item"
                          >
                            <Trash2 className="h-3.5 w-3.5" />
                          </button>
                        </div>
                      ) : (
                        <span className="text-[11px] text-slate-400">Read-only</span>
                      )}
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      </div>

      {/* Edit Modal */}
      {editingItem && (
        <div className="fixed inset-0 z-50 bg-black/60 flex items-center justify-center p-4">
          <form
            onSubmit={handleUpdate}
            className="w-full max-w-md rounded-2xl bg-white text-navy-950 p-6 shadow-2xl space-y-4"
          >
            <h3 className="text-base font-extrabold">Update Supply Inventory</h3>
            <div>
              <label className="block text-xs font-semibold mb-1">Item Name</label>
              <input
                required
                value={editingItem.item_name}
                onChange={(e) =>
                  setEditingItem({ ...editingItem, item_name: e.target.value })
                }
                className="w-full px-3 py-2 rounded-xl border border-slate-300 text-sm"
              />
            </div>
            <div className="grid grid-cols-2 gap-3">
              <div>
                <label className="block text-xs font-semibold mb-1">Quantity</label>
                <input
                  required
                  type="number"
                  min={0}
                  value={editingItem.quantity}
                  onChange={(e) =>
                    setEditingItem({ ...editingItem, quantity: e.target.value })
                  }
                  className="w-full px-3 py-2 rounded-xl border border-slate-300 text-sm"
                />
              </div>
              <div>
                <label className="block text-xs font-semibold mb-1">Min Threshold</label>
                <input
                  required
                  type="number"
                  min={0}
                  value={editingItem.min_threshold}
                  onChange={(e) =>
                    setEditingItem({ ...editingItem, min_threshold: e.target.value })
                  }
                  className="w-full px-3 py-2 rounded-xl border border-slate-300 text-sm"
                />
              </div>
            </div>
            <div className="flex justify-end gap-2 pt-2">
              <button
                type="button"
                onClick={() => setEditingItem(null)}
                className="px-4 py-2 rounded-xl bg-slate-100 text-xs font-bold"
              >
                Cancel
              </button>
              <button
                type="submit"
                className="px-4 py-2 rounded-xl bg-navy-900 text-white text-xs font-bold"
              >
                Update Stock
              </button>
            </div>
          </form>
        </div>
      )}
    </div>
  );
}
