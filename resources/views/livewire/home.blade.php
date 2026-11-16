<div>
    @section('title', ucwords(str_replace('/', ' ', request()->getRequestUri())))

    <!-- BEGIN page-header -->
    <h1 class="page-header">Hai, Selamat @php
        $hour = date('H');
    @endphp
        @if ($hour >= 3 && $hour < 10)
            Pagi
        @elseif($hour >= 10 && $hour < 15)
            Siang
        @elseif($hour >= 15 && $hour < 18)
            Sore
        @elseif($hour >= 18 && $hour < 19)
            Petang
        @elseif(($hour >= 19 && $hour < 24) || ($hour >= 0 && $hour < 3))
            Malam
        @endif
        <strong>{{ auth()->user()->nama }}</strong>
    </h1>
    <!-- END page-header -->

    <div class="row">
        <div class="col-12">
            <div class="row">
                <div class="col-xl-3 col-md-6">
                    <div class="widget widget-stats bg-teal">
                        <div class="stats-icon stats-icon-lg"><i class="fa fa-users fa-fw"></i></div>
                        <div class="stats-content">
                            <div class="stats-title">KUNJUNGAN BULAN INI</div>
                            <div class="stats-number">{{ $dataPembayaranBulanIni->count() }}</div>
                            <div class="stats-progress progress">
                                <div class="progress-bar" style="width: 100%;"></div>
                            </div>
                        </div>
                    </div>
                </div>
                @role('administrator')
                    <div class="col-xl-3 col-md-6">
                        <div class="widget widget-stats bg-blue">
                            <div class="stats-icon stats-icon-lg"><i class="fa fa-dollar fa-fw"></i></div>
                            <div class="stats-content">
                                <div class="stats-title">OMSET BULAN INI</div>
                                <div class="stats-number text-end fs-12px">
                                    <small>JASA</small> :
                                    {{ number_format_id($dataPembayaranBulanIni->sum(fn($q) => $q->total_tindakan + $q->total_registrasi_paket_perawatan - $q->total_diskon_tindakan), 2) }}
                                    <br><small>OBAT & PRODUK</small> :
                                    {{ number_format_id($dataPembayaranBulanIni->sum(fn($q) => $q->total_resep + $q->total_barang - $q->total_diskon_barang - $q->total_diskon_resep), 2) }}
                                    <br><small>PRABAYAR</small> :
                                    {{ number_format_id($dataPembelianPrabayarBulanIni->sum('total'), 2) }}
                                </div>
                                <div class="stats-progress progress">
                                    <div class="progress-bar" style="width: 100%;"></div>
                                </div>
                            </div>
                        </div>
                    </div>
                    <div class="col-xl-3 col-md-6">
                        <div class="widget widget-stats bg-red">
                            <div class="stats-icon stats-icon-lg"><i class="fa fa-dollar fa-fw"></i></div>
                            <div class="stats-content">
                                <div class="stats-title">PENGELUARAN BULAN INI</div>
                                <div class="stats-number text-end">
                                    {{ number_format_id($dataPengeluaranBulanIni->sum(fn($row) => $row->keuanganJurnalDetail->sum('kredit'))) }}
                                </div>
                                <div class="stats-progress progress">
                                    <div class="progress-bar" style="width: 100%;"></div>
                                </div>
                            </div>
                        </div>
                    </div>
                @endrole
            </div>
        </div>
        @if (auth()->user()->kepegawaian_pegawai_id)
            <div class="col-sm-12 col-md-12 col-lg-12 col-xl-6 col-xxl-6 col-xs-12">
                <div class="panel panel-inverse" data-sortable-id="index-6">
                    <div class="panel-heading ui-sortable-handle">
                        <h4 class="panel-title">Jadwal Shift</h4>
                        <div class="panel-heading-btn">
                            <input id="bulanShift" type="month" class="form-control w-auto"
                                wire:model.lazy="bulanShift">
                        </div>
                    </div>
                    <div class="row text-center p-2">
                        @foreach ($dataJadwalShiftPegawai as $i => $row)
                            <div class="col-xl-2 col-lg-3 col-md-4 col-sm-4 col-4">
                                <div
                                    class="card w-100 text-center  @if ($dataJadwalShiftPegawai[$i]['absen'] !== false) border-1 bg-cyan-100 border-secondary @else border-1 bg-yellow-100 border-secondary @endif mb-2">
                                    <div class="card-body p-1">
                                        <strong>{{ \Carbon\Carbon::parse($row['tanggal'])->format('d') }}</strong><br>
                                        @if ($row['jam_masuk'] && $row['jam_pulang'])
                                            {{ \Carbon\Carbon::parse($row['jam_masuk'])->format('H:i') }} s/d
                                            {{ \Carbon\Carbon::parse($row['jam_pulang'])->format('H:i') }}
                                            <div class="row">
                                                <div class="col-md-6 col-sm-6 col-6">
                                                    <badge class="badge bg-success">Masuk</badge><br>
                                                    <small>
                                                        {{ $row['masuk'] ? \Carbon\Carbon::parse($row['masuk'])->format('H:i') : '' }}
                                                    </small>
                                                </div>
                                                <div class="col-md-6 col-sm-6 col-6">
                                                    <badge class="badge bg-danger">Pulang</badge><br>
                                                    <small>
                                                        {{ $row['pulang'] ? \Carbon\Carbon::parse($row['pulang'])->format('H:i') : '' }}
                                                    </small>
                                                </div>
                                            </div>
                                        @endif
                                    </div>
                                </div>
                            </div>
                        @endforeach
                    </div>
                </div>
            </div>
        @endif
        @role('administrator|supervisor')
            <div class="col-sm-12 col-md-12 col-lg-12 col-xl-6 col-xxl-6 col-xs-12">
                <div class="panel panel-inverse" data-sortable-id="index-6">
                    <div class="panel-heading ui-sortable-handle">
                        <h4 class="panel-title">Pengadaan Barang Jatuh Tempo</h4>
                    </div>
                    <div class="table-responsive fs-11px">
                        <table class="table table-panel align-middle mb-0">
                            <thead>
                                <tr>
                                    <th>No.</th>
                                    <th>No. Tagihan</th>
                                    <th>Vendor</th>
                                    <th>Tanggal</th>
                                    <th class="text-end">Total</th>
                                    <th></th>
                                </tr>
                            </thead>
                            <tbody>
                                @foreach ($dataPengadaanBarangJatuhTempo as $row)
                                    <tr>
                                        <td>{{ $loop->iteration }}</td>
                                        <td nowrap="" nowrap>
                                            {{ $row->no_faktur }}
                                        </td>
                                        <td nowrap="" nowrap>{{ $row->supplier?->nama }}</td>
                                        <td nowrap="" nowrap>
                                            @if ($row->tanggal_jatuh_tempo < date('Y-m-d'))
                                                <span class="badge bg-danger">{{ $row->tanggal_jatuh_tempo }}</span>
                                            @elseif ($row->tanggal_jatuh_tempo = date('Y-m-d'))
                                                <span class="badge bg-warning">{{ $row->tanggal_jatuh_tempo }}</span>
                                            @elseif ($row->tanggal_jatuh_tempo > date('Y-m-d'))
                                                <span class="badge bg-success">{{ $row->tanggal_jatuh_tempo }}</span>
                                            @endif
                                        </td>
                                        <td class="text-end" nowrap>{{ number_format_id($row->total_tagihan) }}</td>
                                        <td>
                                            <a href="/manajemenstok/pengadaanbrgdagang/pelunasan/form?supplier={{ $row->supplier_id }}"
                                                class="btn btn-xs btn-primary">Lunasi</a>
                                        </td>
                                    </tr>
                                @endforeach
                            </tbody>
                        </table>
                    </div>
                </div>
            </div>
        @endrole
    </div>

    <div wire:loading>
        <x-loading />
    </div>
</div>
