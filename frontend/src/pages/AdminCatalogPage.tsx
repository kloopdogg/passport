import { useEffect, useState } from 'react';
import { Card, Button, Modal, Field, Input } from '../components/ui';
import {
  listCategories,
  listStamps,
  createCategory,
  patchCategory,
  deleteCategory,
} from '../api/client';
import type { Category, Stamp } from '../types';
import { useNavigate } from 'react-router-dom';

export function AdminCatalogPage() {
  const navigate = useNavigate();
  const [categories, setCategories] = useState<Category[]>([]);
  const [stamps, setStamps] = useState<Stamp[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);

  const [expandedCategory, setExpandedCategory] = useState<string | null>(null);

  const [showCreateModal, setShowCreateModal] = useState(false);
  const [createForm, setCreateForm] = useState({
    name: '',
    color_hex: '#4A90E2',
  });

  const [editingCategory, setEditingCategory] = useState<Category | null>(null);
  const [showEditModal, setShowEditModal] = useState(false);
  const [editForm, setEditForm] = useState({
    name: '',
    color_hex: '',
  });

  const [deleteConfirm, setDeleteConfirm] = useState<Category | null>(null);

  useEffect(() => {
    loadData();
  }, []);

  async function loadData() {
    try {
      setLoading(true);
      const [catData, stampData] = await Promise.all([
        listCategories(),
        listStamps(),
      ]);
      setCategories(catData);
      setStamps(stampData);
      setError(null);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load catalog');
    } finally {
      setLoading(false);
    }
  }

  async function handleCreate() {
    try {
      setError(null);
      await createCategory(createForm);
      setSuccess('Category created successfully');
      setShowCreateModal(false);
      setCreateForm({ name: '', color_hex: '#4A90E2' });
      await loadData();
      setTimeout(() => setSuccess(null), 3000);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to create category');
    }
  }

  async function handleEdit(category: Category) {
    setEditingCategory(category);
    setEditForm({
      name: category.name,
      color_hex: category.color_hex,
    });
    setShowEditModal(true);
  }

  async function handleSaveEdit() {
    if (!editingCategory) return;
    try {
      setError(null);
      await patchCategory(editingCategory.id, editForm);
      setSuccess('Category updated successfully');
      setShowEditModal(false);
      await loadData();
      setTimeout(() => setSuccess(null), 3000);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to update category');
    }
  }

  async function handleDelete(category: Category) {
    try {
      setError(null);
      await deleteCategory(category.id);
      setSuccess('Category deleted successfully');
      setDeleteConfirm(null);
      await loadData();
      setTimeout(() => setSuccess(null), 3000);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to delete category');
    }
  }

  const categoryStamps = (categoryId: string) =>
    stamps.filter(s => s.category_id === categoryId && s.is_active);

  return (
    <div>
      <div className="page__header">
        <span className="eyebrow">Admin</span>
        <h1>Stamp Catalog</h1>
      </div>

      {error && <div className="alert alert--error">{error}</div>}
      {success && <div className="alert alert--success">{success}</div>}

      <div style={{ marginBottom: '1.5rem', display: 'flex', gap: '0.6rem', justifyContent: 'flex-end' }}>
        <Button onClick={() => navigate('/admin/catalog/create')}>
          Create Stamp
        </Button>
        <Button onClick={() => setShowCreateModal(true)}>
          Create Category
        </Button>
      </div>

      {loading ? (
        <Card>
          <div className="spinner">Loading catalog...</div>
        </Card>
      ) : categories.length === 0 ? (
        <div className="empty-state">
          <div className="empty-state__seal">📚</div>
          <h3 className="empty-state__title">No Categories</h3>
          <p className="empty-state__body">
            Create a category first, then add stamps to it.
          </p>
        </div>
      ) : (
        <Card>
          <div style={{ display: 'flex', flexDirection: 'column', gap: '1rem' }}>
            {categories.map(category => {
              const categoryStampsData = categoryStamps(category.id);
              const isExpanded = expandedCategory === category.id;

              return (
                <div
                  key={category.id}
                  style={{
                    borderBottom: '1px solid var(--border)',
                    paddingBottom: '1rem',
                  }}
                >
                  {/* Category header */}
                  <div
                    style={{
                      display: 'flex',
                      alignItems: 'center',
                      justifyContent: 'space-between',
                      cursor: 'pointer',
                      padding: '0.5rem 0',
                    }}
                    onClick={() =>
                      setExpandedCategory(isExpanded ? null : category.id)
                    }
                  >
                    <div style={{ display: 'flex', alignItems: 'center', gap: '1rem' }}>
                      <div
                        style={{
                          width: '24px',
                          height: '24px',
                          borderRadius: '4px',
                          backgroundColor: category.color_hex,
                        }}
                      />
                      <div>
                        <div className="table-name">{category.name}</div>
                        <div className="table-meta">
                          {categoryStampsData.length} stamp{categoryStampsData.length !== 1 ? 's' : ''}
                        </div>
                      </div>
                    </div>
                    <div
                      style={{
                        display: 'flex',
                        alignItems: 'center',
                        gap: '0.5rem',
                      }}
                      onClick={e => e.stopPropagation()}
                    >
                      <Button
                        variant="ghost"
                        size="sm"
                        onClick={() => handleEdit(category)}
                      >
                        Edit
                      </Button>
                      <Button
                        variant="ghost"
                        size="sm"
                        onClick={() => setDeleteConfirm(category)}
                      >
                        Delete
                      </Button>
                    </div>
                  </div>

                  {/* Expanded stamps list */}
                  {isExpanded && categoryStampsData.length > 0 && (
                    <div
                      style={{
                        marginTop: '1rem',
                        paddingTop: '1rem',
                        borderTop: '1px solid var(--border)',
                      }}
                    >
                      {categoryStampsData.map(stamp => (
                        <div
                          key={stamp.id}
                          style={{
                            display: 'flex',
                            alignItems: 'center',
                            justifyContent: 'space-between',
                            padding: '0.5rem 0',
                            marginLeft: '2.5rem',
                            borderBottom: '1px solid var(--border-dashed)',
                          }}
                        >
                          <div>
                            <div className="table-name">{stamp.title}</div>
                            <div className="table-meta">{stamp.description}</div>
                          </div>
                          <Button
                            variant="ghost"
                            size="sm"
                            onClick={() => navigate(`/admin/catalog/${stamp.id}`)}
                          >
                            Edit
                          </Button>
                        </div>
                      ))}
                    </div>
                  )}
                </div>
              );
            })}
          </div>
        </Card>
      )}

      {/* Create category modal */}
      <Modal
        open={showCreateModal}
        title="Create Category"
        onClose={() => setShowCreateModal(false)}
        actions={
          <div style={{ display: 'flex', gap: '0.6rem' }}>
            <Button variant="ghost" onClick={() => setShowCreateModal(false)}>
              Cancel
            </Button>
            <Button onClick={handleCreate}>
              Create
            </Button>
          </div>
        }
      >
        <div style={{ display: 'flex', flexDirection: 'column', gap: '1rem' }}>
          <Field label="Name">
            <Input
              type="text"
              value={createForm.name}
              onChange={e => setCreateForm({ ...createForm, name: e.target.value })}
              placeholder="e.g. Cloud Architecture"
            />
          </Field>
          <Field label="Color">
            <div style={{ display: 'flex', gap: '0.7rem', alignItems: 'center' }}>
              <input
                type="color"
                value={createForm.color_hex}
                onChange={e => setCreateForm({ ...createForm, color_hex: e.target.value })}
                style={{
                  width: '48px',
                  height: '48px',
                  border: '1px solid var(--border-strong)',
                  borderRadius: 'var(--radius-sm)',
                  cursor: 'pointer',
                }}
              />
              <code>{createForm.color_hex}</code>
            </div>
          </Field>
        </div>
      </Modal>

      {/* Edit category modal */}
      <Modal
        open={showEditModal}
        title={`Edit ${editingCategory?.name}`}
        onClose={() => setShowEditModal(false)}
        actions={
          <div style={{ display: 'flex', gap: '0.6rem' }}>
            <Button variant="ghost" onClick={() => setShowEditModal(false)}>
              Cancel
            </Button>
            <Button onClick={handleSaveEdit}>
              Save
            </Button>
          </div>
        }
      >
        <div style={{ display: 'flex', flexDirection: 'column', gap: '1rem' }}>
          <Field label="Name">
            <Input
              type="text"
              value={editForm.name}
              onChange={e => setEditForm({ ...editForm, name: e.target.value })}
            />
          </Field>
          <Field label="Color">
            <div style={{ display: 'flex', gap: '0.7rem', alignItems: 'center' }}>
              <input
                type="color"
                value={editForm.color_hex}
                onChange={e => setEditForm({ ...editForm, color_hex: e.target.value })}
                style={{
                  width: '48px',
                  height: '48px',
                  border: '1px solid var(--border-strong)',
                  borderRadius: 'var(--radius-sm)',
                  cursor: 'pointer',
                }}
              />
              <code>{editForm.color_hex}</code>
            </div>
          </Field>
        </div>
      </Modal>

      {/* Delete confirmation modal */}
      {deleteConfirm && (
        <Modal
          open={!!deleteConfirm}
          title="Delete Category"
          onClose={() => setDeleteConfirm(null)}
          actions={
            <div style={{ display: 'flex', gap: '0.6rem' }}>
              <Button variant="ghost" onClick={() => setDeleteConfirm(null)}>
                Cancel
              </Button>
              <Button
                variant="danger"
                onClick={() => handleDelete(deleteConfirm)}
              >
                Delete
              </Button>
            </div>
          }
        >
          <p>
            Are you sure you want to delete <strong>{deleteConfirm.name}</strong>?
            {categoryStamps(deleteConfirm.id).length > 0 && (
              <div style={{ marginTop: '1rem', color: 'var(--danger)' }}>
                ⚠️ This category has {categoryStamps(deleteConfirm.id).length} stamp{categoryStamps(deleteConfirm.id).length !== 1 ? 's' : ''}. They will become orphaned.
              </div>
            )}
          </p>
        </Modal>
      )}
    </div>
  );
}
