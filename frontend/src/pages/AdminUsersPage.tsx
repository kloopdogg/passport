import { useEffect, useState } from 'react';
import { Card, Button, Modal, Field, Input, Select } from '../components/ui';
import { listUsers, provisionUser, patchUser } from '../api/client';
import type { User } from '../types';

export function AdminUsersPage() {
  const [users, setUsers] = useState<User[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);

  const [showProvisionModal, setShowProvisionModal] = useState(false);
  const [provisionForm, setProvisionForm] = useState({
    entra_oid: '',
    email: '',
    display_name: '',
    role: 'architect' as const,
    manager_id: '',
  });

  const [editingUser, setEditingUser] = useState<User | null>(null);
  const [showEditModal, setShowEditModal] = useState(false);
  const [editForm, setEditForm] = useState<{
    role: 'admin' | 'manager' | 'architect';
    manager_id: string;
    is_active: boolean;
  }>({
    role: 'architect',
    manager_id: '',
    is_active: true,
  });

  useEffect(() => {
    loadUsers();
  }, []);

  async function loadUsers() {
    try {
      setLoading(true);
      const data = await listUsers();
      setUsers(data);
      setError(null);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load users');
    } finally {
      setLoading(false);
    }
  }

  async function handleProvision() {
    try {
      setError(null);
      const payload: any = {
        entra_oid: provisionForm.entra_oid,
        email: provisionForm.email,
        display_name: provisionForm.display_name,
        role: provisionForm.role,
      };
      if (provisionForm.role === 'architect' && provisionForm.manager_id) {
        payload.manager_id = provisionForm.manager_id;
      }
      await provisionUser(payload);
      setSuccess('User provisioned successfully');
      setShowProvisionModal(false);
      setProvisionForm({
        entra_oid: '',
        email: '',
        display_name: '',
        role: 'architect',
        manager_id: '',
      });
      await loadUsers();
      setTimeout(() => setSuccess(null), 3000);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to provision user');
    }
  }

  async function handleEdit(user: User) {
    setEditingUser(user);
    setEditForm({
      role: user.role,
      manager_id: user.manager_id || '',
      is_active: user.is_active,
    });
    setShowEditModal(true);
  }

  async function handleSaveEdit() {
    if (!editingUser) return;
    try {
      setError(null);
      await patchUser(editingUser.id, editForm);
      setSuccess('User updated successfully');
      setShowEditModal(false);
      await loadUsers();
      setTimeout(() => setSuccess(null), 3000);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to update user');
    }
  }

  const potentialManagers = users.filter(u => u.role === 'manager' || u.role === 'admin');

  return (
    <div>
      <div className="page__header">
        <span className="eyebrow">Admin</span>
        <h1>Users</h1>
      </div>

      {error && <div className="alert alert--error">{error}</div>}
      {success && <div className="alert alert--success">{success}</div>}

      <div style={{ marginBottom: '1.5rem', display: 'flex', justifyContent: 'flex-end' }}>
        <Button onClick={() => setShowProvisionModal(true)}>
          Provision User
        </Button>
      </div>

      {loading ? (
        <Card>
          <div className="spinner">Loading users...</div>
        </Card>
      ) : users.length === 0 ? (
        <div className="empty-state">
          <div className="empty-state__seal">👥</div>
          <h3 className="empty-state__title">No Users</h3>
          <p className="empty-state__body">
            No users have been provisioned yet. Click "Provision User" to get started.
          </p>
        </div>
      ) : (
        <Card>
          <table className="data-table">
            <thead>
              <tr>
                <th>Name</th>
                <th>Email</th>
                <th>Role</th>
                <th>Manager</th>
                <th>Status</th>
                <th></th>
              </tr>
            </thead>
            <tbody>
              {users.map(user => {
                const managerName = user.manager_id
                  ? users.find(u => u.id === user.manager_id)?.display_name
                  : null;
                return (
                  <tr key={user.id}>
                    <td>
                      <div className="table-name">{user.display_name}</div>
                    </td>
                    <td>{user.email}</td>
                    <td>
                      <span style={{ textTransform: 'capitalize' }}>{user.role}</span>
                    </td>
                    <td>{managerName ? <span className="table-name">{managerName}</span> : <span className="table-meta">—</span>}</td>
                    <td>
                      <span style={{ color: user.is_active ? 'var(--text-h)' : 'var(--text-muted)' }}>
                        {user.is_active ? 'Active' : 'Inactive'}
                      </span>
                    </td>
                    <td style={{ textAlign: 'right' }}>
                      <Button
                        variant="ghost"
                        size="sm"
                        onClick={() => handleEdit(user)}
                      >
                        Edit
                      </Button>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </Card>
      )}

      <Modal
        open={showProvisionModal}
        title="Provision User"
        onClose={() => setShowProvisionModal(false)}
        actions={
          <div style={{ display: 'flex', gap: '0.6rem' }}>
            <Button variant="ghost" onClick={() => setShowProvisionModal(false)}>
              Cancel
            </Button>
            <Button onClick={handleProvision}>
              Provision
            </Button>
          </div>
        }
      >
        <div style={{ display: 'flex', flexDirection: 'column', gap: '1rem' }}>
          <Field label="Entra Object ID">
            <Input
              type="text"
              value={provisionForm.entra_oid}
              onChange={e => setProvisionForm({ ...provisionForm, entra_oid: e.target.value })}
              placeholder="UUID from Entra ID"
            />
          </Field>
          <Field label="Email">
            <Input
              type="email"
              value={provisionForm.email}
              onChange={e => setProvisionForm({ ...provisionForm, email: e.target.value })}
              placeholder="user@example.com"
            />
          </Field>
          <Field label="Display Name">
            <Input
              type="text"
              value={provisionForm.display_name}
              onChange={e => setProvisionForm({ ...provisionForm, display_name: e.target.value })}
              placeholder="John Doe"
            />
          </Field>
          <Field label="Role">
            <Select
              value={provisionForm.role}
              onChange={e => setProvisionForm({ ...provisionForm, role: e.target.value as any, manager_id: '' })}
            >
              <option value="architect">Architect</option>
              <option value="manager">Manager</option>
              <option value="admin">Admin</option>
            </Select>
          </Field>
          {provisionForm.role === 'architect' && (
            <Field label="Assigned Manager (Optional)">
              <Select
                value={provisionForm.manager_id}
                onChange={e => setProvisionForm({ ...provisionForm, manager_id: e.target.value })}
              >
                <option value="">— Unassigned —</option>
                {potentialManagers.map(m => (
                  <option key={m.id} value={m.id}>{m.display_name}</option>
                ))}
              </Select>
            </Field>
          )}
        </div>
      </Modal>

      <Modal
        open={showEditModal}
        title={`Edit ${editingUser?.display_name}`}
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
        {editingUser && (
          <div style={{ display: 'flex', flexDirection: 'column', gap: '1rem' }}>
            <Field label="Role">
              <Select
                value={editForm.role}
                onChange={e => setEditForm({ ...editForm, role: e.target.value as any })}
              >
                <option value="architect">Architect</option>
                <option value="manager">Manager</option>
                <option value="admin">Admin</option>
              </Select>
            </Field>
            {editForm.role === 'architect' && (
              <Field label="Assigned Manager">
                <Select
                  value={editForm.manager_id}
                  onChange={e => setEditForm({ ...editForm, manager_id: e.target.value })}
                >
                  <option value="">— Unassigned —</option>
                  {potentialManagers.map(m => (
                    <option key={m.id} value={m.id}>{m.display_name}</option>
                  ))}
                </Select>
              </Field>
            )}
            <Field label="Status">
              <Select
                value={editForm.is_active ? 'active' : 'inactive'}
                onChange={e => setEditForm({ ...editForm, is_active: e.target.value === 'active' })}
              >
                <option value="active">Active</option>
                <option value="inactive">Inactive</option>
              </Select>
            </Field>
          </div>
        )}
      </Modal>
    </div>
  );
}
