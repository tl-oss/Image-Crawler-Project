import request from '@/utils/request'

export const searchImages = (params) => {
  return request({
    url: '/search',
    method: 'post',
    data: params
  })
}

export const downloadImages = (params) => {
  return request({
    url: '/download',
    method: 'post',
    data: params
  })
}

export const downloadSingleImage = (params) => {
  return request({
    url: '/download/single',
    method: 'post',
    params
  })
}

export const getDownloadedImages = (params) => {
  return request({
    url: '/images',
    method: 'get',
    params
  })
}

export const getKeywords = () => {
  return request({
    url: '/keywords',
    method: 'get'
  })
}

export const getStats = () => {
  return request({
    url: '/stats',
    method: 'get'
  })
}

export const clearCache = () => {
  return request({
    url: '/cache/clear',
    method: 'post'
  })
}
