import { useEffect, useState } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { Card, Button, Modal, Field, Input, Textarea } from '../components/ui';
import {
  listStamps,
  listCategories,
  createStamp,
  patchStamp,
  deleteStamp,
  stampImageUrl,
} from '../api/client';
import type { Stamp, Category } from '../types';

export function AdminStampEditPage() {
  const { stampId } = useParams<{ stampId: string }>();
  const navigate = useNavigate();
  const isCreate = stampId === 'create';

  const [stamp, setStamp] = useState<Stamp | null>(null);
  const [categories, setCategories] = useState<Category[]>([]);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);

  const [form, setForm] = useState({
    category_id: '',
    title: '',
    description: '',
    award_criteria: '',
    color_hex_override: '',
  });

  const [imageFile, setImageFile] = useState<File | null>(null);
  const [imagePreview, setImagePreview] = useState<string | null>(null);
  const [showDeleteModal, setShowDeleteModal] = useState(false);

  useEffect(() => {
    loadData();
  }, [stampId]);

  async function loadData() {
    try {
      setLoading(true);
      const catData = await listCategories();
      setCategories(catData);

      if (!isCreate && stampId) {
        const stamps = await listStamps();
        const foundStamp = stamps.find((s: Stamp) => s.id === stampId);
        if (foundStamp) {
          setStamp(foundStamp);
          setForm({
            category_id: foundStamp.category_id,
            title: foundStamp.title,
            description: foundStamp.description,
            award_criteria: foundStamp.award_criteria,
            color_hex_override: foundStamp.color_hex_override || '',
          });
          // Load existing image for preview via the API image endpoint
          setImagePreview(stampImageUrl(foundStamp.id));
        }
      } else {
        // For create, set default category to first available
        if (catData.length > 0) {
          setForm(prev => ({ ...prev, category_id: catData[0].id }));
        }
      }

      setError(null);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load data');
    } finally {
      setLoading(false);
    }
  }

  function handleImageSelect(e: React.ChangeEvent<HTMLInputElement>) {
    const file = e.target.files?.[0];
    if (file) {
      setImageFile(file);
      const reader = new FileReader();
      reader.onload = (event) => {
        setImagePreview(event.target?.result as string);
      };
      reader.readAsDataURL(file);
    }
  }

  async function handleSave() {
    try {
      setError(null);
      setSaving(true);

      const formData = new FormData();
      formData.append('category_id', form.category_id);
      formData.append('title', form.title);
      formData.append('description', form.description);
      formData.append('award_criteria', form.award_criteria);
      if (form.color_hex_override) {
        formData.append('color_hex_override', form.color_hex_override);
      }
      if (imageFile) {
        formData.append('image', imageFile);
      }

      if (isCreate) {
        await createStamp(formData);
        setSuccess('Stamp created successfully');
      } else if (stampId) {
        await patchStamp(stampId, formData);
        setSuccess('Stamp updated successfully');
      }

      setTimeout(() => {
        navigate('/admin/catalog');
      }, 1500);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to save stamp');
    } finally {
      setSaving(false);
    }
  }

  async function handleDeactivate() {
    if (!stampId) return;
    try {
      setError(null);
      await deleteStamp(stampId);
      setSuccess('Stamp deactivated successfully');
      setShowDeleteModal(false);
      setTimeout(() => {
        navigate('/admin/catalog');
      }, 1500);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to deactivate stamp');
    }
  }

  if (loading) {
    return (
      <div className="page">
        <div className="spinner">Loading...</div>
      </div>
    );
  }

  return (
    <div>
      <div className="page__header">
        <button
          className="back-link"
          onClick={() => navigate('/admin/catalog')}
        >
          ← Catalog
        </button>
        <span className="eyebrow">Admin</span>
        <h1>{isCreate ? 'Create Stamp' : 'Edit Stamp'}</h1>
      </div>

      {error && <div className="alert alert--error">{error}</div>}
      {success && <div className="alert alert--success">{success}</div>}

      <div style={{ maxWidth: '600px', margin: '0 auto' }}>
        <Card>
          <div style={{ display: 'flex', flexDirection: 'column', gap: '1.5rem' }}>
            <Field label="Category">
              <select
                className="select"
                value={form.category_id}
                onChange={e => setForm({ ...form, category_id: e.target.value })}
              >
                {categories.map(cat => (
                  <option key={cat.id} value={cat.id}>
                    {cat.name}
                  </option>
                ))}
              </select>
            </Field>

            <Field label="Title">
              <Input
                type="text"
                value={form.title}
                onChange={e => setForm({ ...form, title: e.target.value })}
                placeholder="e.g. Cloud Architecture Master"
              />
            </Field>

            <Field label="Description">
              <Textarea
                value={form.description}
                onChange={e => setForm({ ...form, description: e.target.value })}
                placeholder="Brief description of this stamp"
              />
            </Field>

            <Field label="Award Criteria">
              <Textarea
                value={form.award_criteria}
                onChange={e => setForm({ ...form, award_criteria: e.target.value })}
                placeholder="What does an architect need to do to earn this stamp?"
              />
            </Field>

            <Field label="Color Override (Optional)">
              <div style={{ display: 'flex', gap: '0.7rem', alignItems: 'center' }}>
                <input
                  type="color"
                  value={form.color_hex_override || '#4A90E2'}
                  onChange={e => setForm({ ...form, color_hex_override: e.target.value })}
                  style={{
                    width: '48px',
                    height: '48px',
                    border: '1px solid var(--border-strong)',
                    borderRadius: 'var(--radius-sm)',
                    cursor: 'pointer',
                  }}
                />
                <span className="table-meta">
                  {form.color_hex_override ? form.color_hex_override : '(uses category color)'}
                </span>
              </div>
            </Field>

            <Field label="Image (PNG)">
              <div style={{ display: 'flex', flexDirection: 'column', gap: '1rem' }}>
                {imagePreview && (
                  <div
                    style={{
                      display: 'flex',
                      alignItems: 'center',
                      justifyContent: 'center',
                      width: '120px',
                      height: '120px',
                      backgroundColor: 'var(--surface-sunken)',
                      borderRadius: 'var(--radius)',
                      overflow: 'hidden',
                    }}
                  >
                    <img
                      src={imagePreview}
                      alt="Preview"
                      style={{
                        maxWidth: '100%',
                        maxHeight: '100%',
                        objectFit: 'contain',
                      }}
                    />
                  </div>
                )}
                <input
                  type="file"
                  accept="image/png"
                  onChange={handleImageSelect}
                  style={{
                    padding: '0.5rem',
                    border: '1px solid var(--border-strong)',
                    borderRadius: 'var(--radius-sm)',
                    cursor: 'pointer',
                  }}
                />
                {imageFile ? (
                  <span className="table-meta">✓ {imageFile.name} selected</span>
                ) : !imagePreview ? (
                  <span className="table-meta">No image selected</span>
                ) : (
                  <span className="table-meta">Leave empty to keep current image</span>
                )}
              </div>
            </Field>

            <div style={{ display: 'flex', gap: '0.6rem', justifyContent: 'flex-end', paddingTop: '1rem' }}>
              <Button
                variant="ghost"
                onClick={() => navigate('/admin/catalog')}
                disabled={saving}
              >
                Cancel
              </Button>
              {!isCreate && stamp && (
                <Button
                  variant="ghost"
                  onClick={() => setShowDeleteModal(true)}
                  disabled={saving}
                >
                  Deactivate
                </Button>
              )}
              <Button
                onClick={handleSave}
                disabled={saving || !form.category_id || !form.title || !form.description}
              >
                {saving ? 'Saving...' : isCreate ? 'Create' : 'Save'}
              </Button>
            </div>
          </div>
        </Card>
      </div>

      {/* Deactivate confirmation modal */}
      <Modal
        open={showDeleteModal}
        title="Deactivate Stamp"
        onClose={() => setShowDeleteModal(false)}
        actions={
          <div style={{ display: 'flex', gap: '0.6rem' }}>
            <Button
              variant="ghost"
              onClick={() => setShowDeleteModal(false)}
            >
              Cancel
            </Button>
            <Button
              variant="danger"
              onClick={handleDeactivate}
            >
              Deactivate
            </Button>
          </div>
        }
      >
        <p>
          Deactivate <strong>{form.title}</strong>? It will no longer be available for new awards,
          but existing awards will remain in architect passports.
        </p>
      </Modal>
    </div>
  );
}
