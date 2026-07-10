document.addEventListener('alpine:init', () => {
  Alpine.data('sidebar', () => ({
    mobileOpen: false,
    init() {
      if (window.innerWidth < 768) this.mobileOpen = false;
    },
    toggle() {
      if (window.innerWidth < 768) {
        this.mobileOpen = !this.mobileOpen;
      } else {
        this.$el.closest('aside').classList.toggle('sidebar-collapsed');
      }
    },
    closeMobile() { this.mobileOpen = false; }
  }));

  Alpine.data('toast', () => ({
    messages: [],
    add(type, text) {
      const id = Date.now();
      this.messages.push({ id, type, text });
      setTimeout(() => { this.messages = this.messages.filter(m => m.id !== id); }, 5000);
    },
    remove(id) { this.messages = this.messages.filter(m => m.id !== id); }
  }));

  Alpine.data('confirmModal', () => ({
    show: false,
    title: '',
    message: '',
    confirmAction: null,
    open(title, message, action) {
      this.title = title;
      this.message = message;
      this.confirmAction = action;
      this.show = true;
    },
    confirm() { if (this.confirmAction) this.confirmAction(); this.show = false; },
    cancel() { this.show = false; }
  }));
});

document.addEventListener('DOMContentLoaded', () => {
  if (typeof lucide !== 'undefined') lucide.createIcons();

  document.querySelectorAll('[data-confirm]').forEach(el => {
    el.addEventListener('submit', (e) => {
      if (!confirm(el.dataset.confirm || 'Are you sure?')) e.preventDefault();
    });
  });

  document.querySelectorAll('[data-auto-submit]').forEach(el => {
    el.addEventListener('change', () => { el.closest('form')?.submit(); });
  });
});
