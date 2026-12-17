<template>
  <div style="padding: 20px">
    <el-card style="margin-bottom: 20px">
      <template #header>
        <div style="display: flex; justify-content: space-between; align-items: center">
          <div style="font-size: 16px; font-weight: bold">
            <span>{{ lab?.name || '健身房器材列表' }}</span>
          </div>
          <div>
            <el-button type="primary" @click="openReserveDialog(null)" :disabled="!lab"
              >预约健身房</el-button
            >
            <el-button :icon="Back" @click="router.push('/manager/lablist')">返回</el-button>
          </div>
        </div>
      </template>
      <div v-if="lab" style="color: #606; margin-bottom: 16px">
        <div style="margin-bottom: 10px">{{ lab.description }}</div>
        <div>
          位置：{{ lab.location }}<span style="margin: 0 10px">|</span>容纳 {{ lab.capacity }} 人
          <span style="margin: 0 10px">|</span>开放：{{
            lab.open_time && lab.close_time ? `${lab.open_time} - ${lab.close_time}` : '-'
          }}
        </div>
      </div>

      <el-input
        placeholder="请输入器材名称或型号查询"
        v-model="params.keywords"
        clearable
        style="width: 300px; margin-right: 10px"
        @keyup.enter="handleSearch"
        @clear="handleSearch"
      />
      <el-button type="primary" :icon="Search" @click="handleSearch">查询</el-button>

      <el-table :data="tableData" v-loading="loading" style="width: 100%">
        <el-table-column label="图片" width="80">
          <template #default="{ row }">
            <div style="min-height: 50px; display: flex; align-items: center">
              <el-image
                v-if="row.img"
                style="display: block; width: 50px; height: 50px; border-radius: 6px"
                :src="row.img"
                :preview-src-list="[row.img]"
                :preview-teleported="true"
                alt=""
              />
            </div>
          </template>
        </el-table-column>
        <el-table-column prop="name" label="名称" width="140" />
        <el-table-column prop="spec" label="型号" show-overflow-tooltip />
        <el-table-column prop="quantity" label="数量" width="80" />
        <el-table-column label="状态" width="90">
          <template #default="{ row }">
            <el-tag :type="row.status === 1 ? 'success' : 'warning'">
              {{ row.status === 1 ? '正常' : '维修' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="description" label="说明" show-overflow-tooltip />
        <el-table-column label="操作" width="100">
          <template #default="{ row }">
            <el-button link type="primary" @click="openReserveDialog(row)">预约</el-button>
          </template>
        </el-table-column>
      </el-table>

      <el-empty v-if="!loading && tableData.length === 0" description="暂无器材" />

      <div style="margin-top: 20px; text-align: right">
        <el-pagination
          background
          layout="total, prev, pager, next"
          :total="total"
          :current-page="params.page"
          :page-size="params.pageSize"
          @current-change="handlePageChange"
        />
      </div>
    </el-card>

    <ReservDialog
      v-model:visible="reserveVisible"
      :lab-id="lab?.id"
      :equipment-id="currentEquipment?.id"
      :equipment-name="currentEquipment?.name"
      :lab-name="lab?.name"
    ></ReservDialog>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { Search, Back } from '@element-plus/icons-vue'
import { getEquipmentPageList } from '@/api/equipment'
import { getLab } from '@/api/lab'
import ReservDialog from '@/components/ReservDialog.vue'

const route = useRoute()
const router = useRouter()

const lab = ref(null)
const loading = ref(false)
const tableData = ref([])
const total = ref(0)
const reserveVisible = ref(false)
const currentEquipment = ref(null)

const params = reactive({
  page: 1,
  pageSize: 10,
  keywords: '',
  gym_id: Number(route.query.gym_id) || null
})

const loadLabDetail = async () => {
  if (!params.gym_id) return
  try {
    const res = await getLab(params.gym_id)
    if (res.code === 200) {
      lab.value = res.data
    }
  } catch (e) {
    // 静默失败
  }
}

const load = async () => {
  loading.value = true
  try {
    const res = await getEquipmentPageList({
      page: params.page,
      page_size: params.pageSize,
      keywords: params.keywords || undefined,
      gym_id: params.gym_id || undefined
    })
    if (res.code === 200) {
      tableData.value = res.data?.items || []
      total.value = res.data?.total || 0
    }
  } catch (e) {
    ElMessage.error('加载失败')
  } finally {
    loading.value = false
  }
}

function openReserveDialog(equipment) {
  currentEquipment.value = equipment
  reserveVisible.value = true
}

const handleSearch = () => {
  params.page = 1
  load()
}

const handlePageChange = (page) => {
  params.page = page
  load()
}

onMounted(() => {
  loadLabDetail()
  load()
})
</script>
