<template>
  <div class="main-container">
    <div class="header">
      <h1>🖼️ Pixabay 图片爬虫</h1>
      <p>搜索并下载 Pixabay 免费高清图片</p>
    </div>

    <div class="content-card">
      <el-tabs v-model="activeTab" class="tabs-wrapper">
        <el-tab-pane label="🔍 搜索图片" name="search">
          <div class="search-section">
            <div class="search-form">
              <el-input
                v-model="keyword"
                placeholder="输入搜索关键词，如：flower, landscape, cat..."
                size="large"
                style="flex: 1; min-width: 250px;"
                @keyup.enter="handleSearch"
              >
                <template #prefix>
                  <el-icon><Search /></el-icon>
                </template>
              </el-input>
              
              <el-input-number
                v-model="count"
                :min="1"
                :max="100"
                size="large"
                label="数量"
              />
              
              <el-switch
                v-model="autoDownload"
                active-text="自动下载"
                inactive-text="仅搜索"
                size="large"
              />
              
              <el-button
                type="primary"
                size="large"
                :loading="searching"
                @click="handleSearch"
              >
                <el-icon><Search /></el-icon>
                搜索
              </el-button>
              
              <el-button
                size="large"
                @click="handleClearCache"
              >
                <el-icon><Refresh /></el-icon>
                清空缓存
              </el-button>
            </div>
          </div>

          <div class="stats-bar" v-if="stats">
            <div class="stat-item">
              <div class="stat-value">{{ stats.total_images }}</div>
              <div class="stat-label">已下载图片</div>
            </div>
            <div class="stat-item">
              <div class="stat-value">{{ stats.total_keywords }}</div>
              <div class="stat-label">关键词分类</div>
            </div>
            <div class="stat-item">
              <div class="stat-value">{{ stats.total_size_mb }} MB</div>
              <div class="stat-label">存储空间</div>
            </div>
          </div>

          <div v-if="keywords.length > 0" style="margin-bottom: 20px;">
            <h3 style="margin-bottom: 10px; color: #666;">📂 已搜索的关键词：</h3>
            <div style="display: flex; gap: 10px; flex-wrap: wrap;">
              <div
                v-for="kw in keywords"
                :key="kw.keyword"
                class="keyword-chip"
                @click="keyword = kw.keyword; handleSearch()"
              >
                {{ kw.keyword }}
                <span class="count">{{ kw.count }}</span>
              </div>
            </div>
          </div>

          <div v-if="searchResults.length > 0 || searching" class="progress-section">
            <div v-if="searching" class="download-status">
              <el-icon :size="24" color="#409eff"><Loading /></el-icon>
              <span>正在搜索图片...</span>
            </div>
            
            <div v-if="downloading" class="download-status">
              <el-progress
                :percentage="downloadProgress"
                :status="downloading ? '' : 'success'"
                style="flex: 1;"
              />
              <span>{{ downloadStatus }}</span>
            </div>
          </div>

          <div
            v-if="selectedImages.length > 0"
            class="batch-actions"
          >
            <el-checkbox
              :model-value="isAllSelected"
              :indeterminate="isIndeterminate"
              @change="handleSelectAll"
            >
              全选 ({{ selectedImages.length }}/{{ searchResults.length }})
            </el-checkbox>
            <el-button
              type="success"
              :loading="downloading"
              @click="handleBatchDownload"
            >
              <el-icon><Download /></el-icon>
              批量下载选中 ({{ selectedImages.length }})
            </el-button>
            <el-button @click="clearSelection">
              取消选择
            </el-button>
          </div>

          <div v-if="searchResults.length > 0" class="image-grid">
            <div
              v-for="(image, index) in paginatedResults"
              :key="image.image_url"
              class="image-card"
            >
              <div class="image-wrapper">
                <div class="checkbox-overlay">
                  <el-checkbox
                    :model-value="isSelected(image.image_url)"
                    @change="(val) => toggleSelect(image, val)"
                  />
                </div>
                <div v-if="image.is_downloaded" class="downloaded-badge">
                  ✓ 已下载
                </div>
                <img
                  :src="image.thumbnail_url || image.image_url"
                  :alt="image.title"
                  @error="handleImageError($event, image)"
                />
                <div class="image-overlay">
                  <el-button-group>
                    <el-button
                      type="primary"
                      size="small"
                      @click="previewImage(image)"
                    >
                      <el-icon><View /></el-icon>
                      预览
                    </el-button>
                    <el-button
                      type="success"
                      size="small"
                      :disabled="image.is_downloaded || downloading"
                      @click="handleDownloadSingle(image)"
                    >
                      <el-icon><Download /></el-icon>
                      下载
                    </el-button>
                  </el-button-group>
                </div>
              </div>
              <div class="image-info">
                <div class="image-title" :title="image.title">
                  {{ index + 1 + (currentPage - 1) * pageSize }}. {{ image.title }}
                </div>
                <div class="image-tags" v-if="image.tags && image.tags.length > 0">
                  <span
                    v-for="tag in image.tags.slice(0, 3)"
                    :key="tag"
                    class="tag"
                  >
                    {{ tag }}
                  </span>
                </div>
                <div class="image-actions">
                  <el-button
                    size="small"
                    type="primary"
                    link
                    @click="openDetail(image.detail_url)"
                  >
                    查看详情
                  </el-button>
                </div>
              </div>
            </div>
          </div>

          <div v-else-if="!searching && activeTab === 'search'" class="empty-state">
            <el-icon><Picture /></el-icon>
            <p>输入关键词开始搜索图片</p>
            <p style="font-size: 0.9rem; color: #bbb; margin-top: 10px;">
              提示：Pixabay 提供数百万张免费高清图片
            </p>
          </div>

          <div v-if="searchResults.length > pageSize" class="pagination">
            <el-pagination
              v-model:current-page="currentPage"
              v-model:page-size="pageSize"
              :page-sizes="[12, 24, 48, 96]"
              :total="searchResults.length"
              layout="total, sizes, prev, pager, next, jumper"
            />
          </div>
        </el-tab-pane>

        <el-tab-pane label="📁 已下载" name="downloaded">
          <div style="margin-bottom: 20px;">
            <el-input
              v-model="downloadedFilter"
              placeholder="按关键词筛选..."
              style="max-width: 300px;"
              clearable
            >
              <template #prefix>
                <el-icon><Filter /></el-icon>
              </template>
            </el-input>
            <el-button
              style="margin-left: 10px;"
              @click="loadDownloadedImages"
            >
              <el-icon><Refresh /></el-icon>
              刷新
            </el-button>
          </div>

          <div v-if="downloadedImages.length > 0" class="image-grid">
            <div
              v-for="(image, index) in paginatedDownloaded"
              :key="image.filename"
              class="image-card"
            >
              <div class="image-wrapper">
                <div class="downloaded-badge">
                  ✓ {{ image.size_mb }} MB
                </div>
                <img
                  :src="image.url"
                  :alt="image.filename"
                />
                <div class="image-overlay">
                  <el-button-group>
                    <el-button
                      type="primary"
                      size="small"
                      @click="previewLocalImage(image.url)"
                    >
                      <el-icon><View /></el-icon>
                      预览
                    </el-button>
                    <el-button
                      type="success"
                      size="small"
                      @click="openLocalFile(image.filepath)"
                    >
                      <el-icon><FolderOpened /></el-icon>
                      打开文件夹
                    </el-button>
                  </el-button-group>
                </div>
              </div>
              <div class="image-info">
                <div class="image-title" :title="image.filename">
                  {{ image.filename }}
                </div>
                <div class="image-tags">
                  <span class="tag">{{ image.keyword }}</span>
                  <span class="tag">{{ formatDate(image.download_time) }}</span>
                </div>
              </div>
            </div>
          </div>

          <div v-else class="empty-state">
            <el-icon><Folder /></el-icon>
            <p>暂无已下载的图片</p>
            <p style="font-size: 0.9rem; color: #bbb; margin-top: 10px;">
              切换到「搜索图片」标签开始下载
            </p>
          </div>

          <div v-if="downloadedImages.length > pageSize" class="pagination">
            <el-pagination
              v-model:current-page="downloadedPage"
              v-model:page-size="pageSize"
              :page-sizes="[12, 24, 48, 96]"
              :total="downloadedImages.length"
              layout="total, sizes, prev, pager, next, jumper"
            />
          </div>
        </el-tab-pane>
      </el-tabs>
    </div>

    <el-dialog
      v-model="previewVisible"
      :title="previewTitle"
      width="80%"
      align-center
    >
      <img
        :src="previewUrl"
        style="width: 100%; border-radius: 8px;"
      />
      <template #footer>
        <el-button @click="previewVisible = false">关闭</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import {
  Search,
  Refresh,
  Download,
  View,
  Picture,
  Folder,
  FolderOpened,
  Filter,
  Loading
} from '@element-plus/icons-vue'
import {
  searchImages,
  downloadImages,
  downloadSingleImage,
  getDownloadedImages,
  getKeywords,
  getStats,
  clearCache
} from '@/api'

const activeTab = ref('search')
const keyword = ref('')
const count = ref(10)
const autoDownload = ref(false)
const searching = ref(false)
const downloading = ref(false)
const downloadProgress = ref(0)
const downloadStatus = ref('')
const searchResults = ref([])
const selectedImages = ref([])
const currentPage = ref(1)
const pageSize = ref(12)
const previewVisible = ref(false)
const previewUrl = ref('')
const previewTitle = ref('')

const downloadedImages = ref([])
const downloadedFilter = ref('')
const downloadedPage = ref(1)
const keywords = ref([])
const stats = ref(null)

const paginatedResults = computed(() => {
  const start = (currentPage.value - 1) * pageSize.value
  const end = start + pageSize.value
  return searchResults.value.slice(start, end)
})

const filteredDownloaded = computed(() => {
  if (!downloadedFilter.value) return downloadedImages.value
  return downloadedImages.value.filter(img =>
    img.keyword.toLowerCase().includes(downloadedFilter.value.toLowerCase())
  )
})

const paginatedDownloaded = computed(() => {
  const start = (downloadedPage.value - 1) * pageSize.value
  const end = start + pageSize.value
  return filteredDownloaded.value.slice(start, end)
})

const isAllSelected = computed(() => {
  return searchResults.value.length > 0 && selectedImages.value.length === searchResults.value.length
})

const isIndeterminate = computed(() => {
  return selectedImages.value.length > 0 && selectedImages.value.length < searchResults.value.length
})

const isSelected = (url) => {
  return selectedImages.value.some(img => img.image_url === url)
}

const toggleSelect = (image, value) => {
  if (value) {
    selectedImages.value.push(image)
  } else {
    selectedImages.value = selectedImages.value.filter(img => img.image_url !== image.image_url)
  }
}

const handleSelectAll = (value) => {
  if (value) {
    selectedImages.value = [...searchResults.value]
  } else {
    selectedImages.value = []
  }
}

const clearSelection = () => {
  selectedImages.value = []
}

const handleSearch = async () => {
  if (!keyword.value.trim()) {
    ElMessage.warning('请输入搜索关键词')
    return
  }

  searching.value = true
  searchResults.value = []
  selectedImages.value = []
  currentPage.value = 1

  try {
    const result = await searchImages({
      keyword: keyword.value.trim(),
      count: count.value,
      page: 1,
      auto_download: autoDownload.value
    })

    if (result.success) {
      searchResults.value = result.images
      ElMessage.success(result.message)
      
      if (autoDownload.value) {
        searchResults.value.forEach(img => img.is_downloaded = true)
      }
      
      await loadStats()
      await loadKeywords()
    } else {
      ElMessage.error(result.message)
    }
  } catch (error) {
    ElMessage.error('搜索失败: ' + (error.message || '未知错误'))
  } finally {
    searching.value = false
  }
}

const handleDownloadSingle = async (image) => {
  try {
    const result = await downloadSingleImage({
      keyword: keyword.value.trim(),
      image_url: image.image_url,
      title: image.title,
      detail_url: image.detail_url
    })

    if (result.success) {
      image.is_downloaded = true
      ElMessage.success(result.message || '下载成功')
      await loadStats()
    } else {
      ElMessage.error(result.message || '下载失败')
    }
  } catch (error) {
    ElMessage.error('下载失败: ' + (error.message || '未知错误'))
  }
}

const handleBatchDownload = async () => {
  if (selectedImages.value.length === 0) {
    ElMessage.warning('请先选择要下载的图片')
    return
  }

  try {
    await ElMessageBox.confirm(
      `确定要下载选中的 ${selectedImages.value.length} 张图片吗？`,
      '确认下载',
      {
        confirmButtonText: '确定',
        cancelButtonText: '取消',
        type: 'info'
      }
    )
  } catch {
    return
  }

  downloading.value = true
  downloadProgress.value = 0
  downloadStatus.value = '准备下载...'

  try {
    const result = await downloadImages({
      keyword: keyword.value.trim(),
      images: selectedImages.value
    })

    if (result.success) {
      ElMessage.success(result.message)
      
      result.results.forEach(r => {
        if (r.success) {
          const img = searchResults.value.find(i => i.image_url === r.image_url)
          if (img) img.is_downloaded = true
        }
      })
      
      await loadStats()
      await loadKeywords()
    } else {
      ElMessage.error(result.message)
    }
  } catch (error) {
    ElMessage.error('批量下载失败: ' + (error.message || '未知错误'))
  } finally {
    downloading.value = false
    downloadProgress.value = 100
    downloadStatus.value = '下载完成'
  }
}

const handleImageError = (event, image) => {
  event.target.src = image.image_url
}

const previewImage = (image) => {
  previewUrl.value = image.image_url
  previewTitle.value = image.title
  previewVisible.value = true
}

const previewLocalImage = (url) => {
  previewUrl.value = url
  previewTitle.value = '图片预览'
  previewVisible.value = true
}

const openDetail = (url) => {
  window.open(url, '_blank')
}

const openLocalFile = (filepath) => {
  ElMessage.info('文件路径: ' + filepath)
}

const handleClearCache = async () => {
  try {
    await ElMessageBox.confirm(
      '确定要清空爬虫缓存吗？',
      '确认清空',
      {
        confirmButtonText: '确定',
        cancelButtonText: '取消',
        type: 'warning'
      }
    )
    
    const result = await clearCache()
    if (result.success) {
      ElMessage.success(result.message)
    } else {
      ElMessage.error(result.message)
    }
  } catch {
  }
}

const loadStats = async () => {
  try {
    const result = await getStats()
    if (result.success) {
      stats.value = result
    }
  } catch (error) {
    console.error('加载统计信息失败:', error)
  }
}

const loadKeywords = async () => {
  try {
    const result = await getKeywords()
    if (result.success) {
      keywords.value = result.keywords
    }
  } catch (error) {
    console.error('加载关键词失败:', error)
  }
}

const loadDownloadedImages = async () => {
  try {
    const result = await getDownloadedImages({
      keyword: downloadedFilter.value || undefined,
      page_size: 1000
    })
    if (result.success) {
      downloadedImages.value = result.images
      downloadedPage.value = 1
    }
  } catch (error) {
    console.error('加载已下载图片失败:', error)
  }
}

const formatDate = (timestamp) => {
  if (!timestamp) return ''
  const date = new Date(timestamp * 1000)
  return date.toLocaleDateString('zh-CN')
}

onMounted(() => {
  loadStats()
  loadKeywords()
  loadDownloadedImages()
})
</script>
