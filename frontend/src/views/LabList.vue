<template>
  <div style="padding: 20px">
    <el-card style="margin-bottom: 20px">
      <template #header>
        <div style="font-size: 16px; font-weight: bold">
          <span>健身房列表</span>
        </div>
      </template>

      <el-input
        placeholder="请输入健身房名称查询"
        v-model="params.keywords"
        clearable
        style="width: 300px; margin-right: 10px"
        @keyup.enter="handleSearch"
        @clear="handleSearch"
      />
      <el-button type="primary" :icon="Search" @click="handleSearch">查询</el-button>

      <div
        v-loading="loading"
        style="
          display: grid;
          margin-top: 20px;
          grid-template-columns: repeat(auto-fill, minmax(300px, 1fr));
          gap: 20px;
        "
      >
        <el-card v-for="lab in tableData" :key="lab.id" shadow="hover">
          <div
            style="
              height: 150px;
              background: #f5f7fa;
              border-radius: 6px;
              margin-bottom: 12px;
              display: flex;
              align-items: center;
              justify-content: center;
            "
          >
            <img
              v-if="lab.img"
              :src="lab.img"
              style="width: 100%; height: 100%; object-fit: cover; border-radius: 6px"
            />
            <el-icon v-else :size="48" color="#909399"><OfficeBuilding /></el-icon>
          </div>
          <div style="font-size: 18px; font-weight: bold; margin-bottom: 8px">{{ lab.name }}</div>
          <div style="font-size: 13px; color: #606266; margin-bottom: 4px">
            <el-icon><Location /></el-icon> {{ lab.location || '暂无' }}
          </div>
          <div style="font-size: 13px; color: #606266; margin-bottom: 4px">
            <el-icon><Clock /></el-icon> {{ lab.open_time || '--' }} - {{ lab.close_time || '--' }}
          </div>
          <div style="font-size: 13px; color: #606266; margin-bottom: 8px">
            <el-icon><User /></el-icon> 容量 {{ lab.capacity }} 人
          </div>
          <div style="font-size: 12px; color: #909399">{{ lab.description || '暂无描述' }}</div>
          <div style="margin-top: 12px; display: flex; gap: 8px">
            <el-button style="flex: 1" @click="handleViwEquipment(lab)">查看器材</el-button>
            <el-button style="flex: 1" type="primary" @click="handleReserve(lab)">预约</el-button>
          </div>
        </el-card>
      </div>

      <el-empty v-if="!loading && tableData.length === 0" description="暂无健身房" />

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
      :lab-id="currentLab?.id"
      :lab-name="currentLab?.name"
    ></ReservDialog>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import { getLabPageList } from '@/api/lab'
import router from '@/router'
import { Search, OfficeBuilding, Location, Clock, User } from '@element-plus/icons-vue'
import ReservDialog from '@/components/ReservDialog.vue'

const params = reactive({
  page: 1,
  pageSize: 12,
  keywords: ''
})

const loading = ref(false)
const tableData = ref([])
const total = ref(0)
const reserveVisible = ref(false)
const currentLab = ref(null)

const load = async () => {
  loading.value = true
  try {
    const res = await getLabPageList({
      page: params.page,
      page_size: params.pageSize,
      keywords: params.keywords || undefined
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

const handleViwEquipment = (lab) => {
  router.push({ path: '/manager/lab-equipment', query: { gym_id: lab.id } })
}

const handleReserve = (lab) => {
  currentLab.value = lab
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

onMounted(() => load())
</script>
