<template>
  <div>
    <section class="card mb-16">
      <div class="filters">
        <input v-model.trim="keyword" class="input" placeholder="搜索用户名或昵称" @keyup.enter="search" />
        <button class="btn btn-primary btn-sm" @click="search">查询</button>
        <button class="btn btn-ghost btn-sm" @click="reset">重置</button>
        <span class="spacer"></span>
        <span class="muted">共 {{ total }} 位用户</span>
      </div>
    </section>

    <section class="card card-flat" style="padding: 8px 18px 18px">
      <div v-if="loading" class="empty">正在加载…</div>
      <table v-else class="table">
        <thead>
          <tr>
            <th>ID</th>
            <th>用户名</th>
            <th>昵称</th>
            <th>角色</th>
            <th>状态</th>
            <th>注册时间</th>
            <th>最近登录</th>
            <th style="width: 180px">操作</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="item in users" :key="item.id">
            <td class="num">{{ item.id }}</td>
            <td><strong>{{ item.username }}</strong></td>
            <td>{{ item.nickname || '—' }}</td>
            <td>
              <span class="tag" :class="item.role === 'admin' ? 'tag-gold' : 'tag-muted'">
                {{ item.role === 'admin' ? '管理员' : '普通用户' }}
              </span>
            </td>
            <td>
              <span class="tag" :class="item.is_active ? 'tag-lime' : 'tag-orange'">
                {{ item.is_active ? '正常' : '已停用' }}
              </span>
            </td>
            <td class="num muted">{{ formatTime(item.created_at) }}</td>
            <td class="num muted">{{ formatTime(item.last_login) }}</td>
            <td>
              <div class="row" style="gap: 6px">
                <button
                  class="btn btn-sm"
                  :class="item.is_active ? 'btn-danger' : 'btn-ghost'"
                  :disabled="item.role === 'admin'"
                  @click="toggle(item)"
                >
                  {{ item.is_active ? '停用' : '启用' }}
                </button>
                <button class="btn btn-danger btn-sm" :disabled="item.role === 'admin'" @click="remove(item)">
                  删除
                </button>
              </div>
            </td>
          </tr>
        </tbody>
      </table>

      <div v-if="users.length" class="pager">
        <span>第 {{ page }} / {{ totalPages }} 页</span>
        <button :disabled="page <= 1" @click="go(page - 1)">上一页</button>
        <button :disabled="page >= totalPages" @click="go(page + 1)">下一页</button>
      </div>
    </section>
  </div>
</template>

<script setup>
import { computed, onMounted, ref } from 'vue'
import { adminApi, errorText } from '../../api'

const users = ref([])
const total = ref(0)
const page = ref(1)
const size = 10
const keyword = ref('')
const loading = ref(false)
const totalPages = computed(() => Math.max(Math.ceil(total.value / size), 1))

function formatTime(value) {
  if (!value) return '—'
  return String(value).replace('T', ' ').slice(0, 16)
}

async function load() {
  loading.value = true
  try {
    const { data } = await adminApi.users({ page: page.value, size, keyword: keyword.value })
    users.value = data.items
    total.value = data.total
  } catch (e) {
    window.alert(errorText(e))
  } finally {
    loading.value = false
  }
}

function search() {
  page.value = 1
  load()
}
function reset() {
  keyword.value = ''
  search()
}
function go(target) {
  if (target < 1 || target > totalPages.value) return
  page.value = target
  load()
}

async function toggle(item) {
  const action = item.is_active ? '停用' : '启用'
  if (!window.confirm(`确定${action}用户「${item.username}」吗？`)) return
  try {
    await adminApi.setUserStatus(item.id, !item.is_active)
    await load()
  } catch (e) {
    window.alert(errorText(e))
  }
}

async function remove(item) {
  if (!window.confirm(`删除用户「${item.username}」会同时删除其全部识别记录，确定吗？`)) return
  try {
    await adminApi.removeUser(item.id)
    if (users.value.length === 1 && page.value > 1) page.value -= 1
    await load()
  } catch (e) {
    window.alert(errorText(e))
  }
}

onMounted(load)
</script>

<style scoped>
.filters { display: flex; align-items: center; gap: 10px; }
.filters .input { max-width: 300px; }
.muted { color: var(--muted); font-size: 12.5px; }
</style>
